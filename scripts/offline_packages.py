"""Build and use an offline package folder ("wheelhouse") for the PanelGuard labs.

Run `download` on a machine that has internet access and enough free disk. It downloads binary wheels for ONE target
operating system and Python version. The target can differ from the machine you run it on. Copy the folder to the
laptops, then run `install` there. No network is used by `install`.

    python scripts/offline_packages.py download --os windows|macos-arm|macos-intel|linux [--python 3.12] [--days all|1-4]
                                                [--dest wheelhouse] [--constraints auto|none|FILE]
                                                [--macos-version 12.0] [--glibc 2.28] [--torch-cpu-index | --no-torch-cpu-index]
    python scripts/offline_packages.py install --from wheelhouse/windows-py3.12
    python scripts/offline_packages.py check

`download` writes <dest>/<os>-py<version>/ with the wheels and MANIFEST.txt (file, bytes, sha256, total, date, pip
version, the exact pip commands). `--days 1-4` leaves out requirements/vision.txt (PyTorch, the largest part).

Why the script sets the target "environment markers": pip evaluates dependency markers such as
`colorama; sys_platform == "win32"` against the machine that RUNS pip, even with --platform. Without a fix, a Windows
folder built on Linux misses colorama and pywin32, and gets Linux-only packages such as triton. The script runs pip with
the marker values of the target system, so the folder has what the target laptop needs.

Python standard library only. Runs on Python 3.8 or newer on Windows, macOS and Linux.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REQ_DAYS_1_4 = ["requirements/dev.txt", "requirements/rag.txt", "requirements/agents.txt"]
REQ_VISION = "requirements/vision.txt"
TORCH_CPU_INDEX = "https://download.pytorch.org/whl/cpu"
SUPPORTED_PYTHON = ((3, 11), (3, 13))  # inclusive range the labs support

OS_CHOICES = ("windows", "macos-arm", "macos-intel", "linux")


# --------------------------------------------------------------------------------------------------------------------
# Target platform: wheel platform tags and marker values
# --------------------------------------------------------------------------------------------------------------------
DEFAULT_MACOS = {"macos-arm": "14.0", "macos-intel": "12.0"}


def platform_tags(target_os: str, macos_version: str | None = None, glibc: str = "2.28") -> list[str]:
    """Wheel platform tags pip should accept for the target system.

    macOS: pip itself adds every older macOS version and the universal2 tag for the version given here.
    Linux: pip does not expand manylinux_2_X tags, so the list is written out from the given glibc down to 2.17.
    """
    if target_os == "windows":
        return ["win_amd64"]
    if target_os in ("macos-arm", "macos-intel"):
        macos_version = macos_version or DEFAULT_MACOS[target_os]
        major, _, minor = macos_version.partition(".")
        if not major.isdigit() or (minor and not minor.isdigit()):
            raise UserError(f"--macos-version must look like 12.0 or 14.0, not {macos_version!r}.")
        arch = "arm64" if target_os == "macos-arm" else "x86_64"
        return [f"macosx_{int(major)}_{int(minor or 0)}_{arch}"]
    if target_os == "linux":
        m = re.fullmatch(r"2\.(\d+)", glibc)
        if not m or int(m.group(1)) < 17:
            raise UserError(f"--glibc must look like 2.28 (2.17 or newer), not {glibc!r}.")
        tags = [f"manylinux_2_{x}_x86_64" for x in range(int(m.group(1)), 16, -1)]
        return tags + ["manylinux2014_x86_64"]  # pip adds manylinux2010 and manylinux1 for this one
    raise UserError(f"Unknown --os {target_os!r}. Use one of: {', '.join(OS_CHOICES)}.")


def marker_environment(target_os: str, python: str) -> dict:
    """PEP 508 marker values of the target system (used for `; sys_platform == ...` style dependencies)."""
    full = python if python.count(".") == 2 else python + ".0"
    short = ".".join(full.split(".")[:2])
    base = {
        "implementation_name": "cpython",
        "implementation_version": full,
        "platform_python_implementation": "CPython",
        "python_version": short,
        "python_full_version": full,
        "platform_release": "",
        "platform_version": "",
    }
    per_os = {
        "windows": {"os_name": "nt", "sys_platform": "win32", "platform_system": "Windows", "platform_machine": "AMD64"},
        "macos-arm": {"os_name": "posix", "sys_platform": "darwin", "platform_system": "Darwin", "platform_machine": "arm64"},
        "macos-intel": {"os_name": "posix", "sys_platform": "darwin", "platform_system": "Darwin", "platform_machine": "x86_64"},
        "linux": {"os_name": "posix", "sys_platform": "linux", "platform_system": "Linux", "platform_machine": "x86_64"},
    }
    base.update(per_os[target_os])
    return base


def parse_python(value: str) -> str:
    """'3.12' or '3.12.7' -> the same string; anything else is an error."""
    if not re.fullmatch(r"3\.\d{1,2}(\.\d{1,2})?", value):
        raise UserError(f"--python must look like 3.12 (or 3.12.7), not {value!r}.")
    return value


def short_python(value: str) -> str:
    return ".".join(value.split(".")[:2])


# --------------------------------------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------------------------------------
class UserError(Exception):
    """An error with a plain message for the person running the script."""


def build_requirements() -> list[str]:
    """[build-system] requires from pyproject.toml (needed for `pip install -e .` without network)."""
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    try:
        import tomllib  # Python 3.11+

        return list(tomllib.loads(text).get("build-system", {}).get("requires", []))
    except ImportError:
        m = re.search(r"^\[build-system\][^\[]*?^requires\s*=\s*\[(.*?)\]", text, re.S | re.M)
        if not m:
            return ["setuptools", "wheel"]
        return re.findall(r"[\"']([^\"']+)[\"']", m.group(1))


def default_constraints(python: str, days: str) -> Path | None:
    """The tested `pip freeze` that matches this Python version and day set, if there is one."""
    tested = REPO / "requirements" / "tested"
    py = "py" + short_python(python).replace(".", "")
    names = [f"{py}-all.txt", f"{py}-days1to4.txt"] if days == "all" else [f"{py}-days1to4.txt"]
    for name in names:
        if (tested / name).is_file():
            return tested / name
    return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pip_version() -> str:
    out = subprocess.run([sys.executable, "-m", "pip", "--version"], capture_output=True, text=True)
    if out.returncode != 0:
        raise UserError("pip is not available for this Python. Install pip first (python -m ensurepip --upgrade).")
    return out.stdout.split(" from ")[0].strip()


# pip runs inside this small program. It replaces the marker values of the running machine with those of the target.
_PIP_WITH_TARGET_MARKERS = r"""
import json, sys
env = json.loads(sys.argv[1])
try:
    from pip._vendor.packaging import markers as _m
    _orig = _m.default_environment
    def _target_environment():
        d = _orig()
        d.update(env)
        return d
    _m.default_environment = _target_environment
except Exception as exc:  # very old or very new pip: run it unchanged and say so
    print("WARNING: could not set target markers (%s); platform-specific dependencies may be wrong." % exc,
          file=sys.stderr)
from pip._internal.cli.main import main
sys.exit(main(sys.argv[2:]))
"""


def run_pip_download(pip_args: list[str], markers: dict, log: list[str]) -> tuple[int, str]:
    """Run `pip download ...` with the target markers. Returns (exit code, combined output)."""
    cmd = [sys.executable, "-c", _PIP_WITH_TARGET_MARKERS, json.dumps(markers, sort_keys=True)] + pip_args
    shown = "pip " + " ".join(_quote(a) for a in pip_args)
    log.append(shown)
    print(f"\n$ {shown}", flush=True)
    proc = subprocess.Popen(cmd, cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = []
    assert proc.stdout is not None
    for line in proc.stdout:
        lines.append(line)
        if line.startswith(("Saved ", "ERROR", "WARNING", "Collecting")) or "No matching distribution" in line:
            print("  " + line.rstrip(), flush=True)
    return proc.wait(), "".join(lines)


def _quote(a: str) -> str:
    return f'"{a}"' if (" " in a or "<" in a or ">" in a) else a


_MISSING_RE = re.compile(r"No matching distribution found for ([^\s]+)|"
                         r"Could not find a version that satisfies the requirement ([^\s]+)")


def missing_packages(output: str) -> list[str]:
    """Names pip could not find a usable wheel for (from pip's error text)."""
    found = []
    for a, b in _MISSING_RE.findall(output):
        name = (a or b).strip()
        if name and name not in found:
            found.append(name)
    # Resolver form: "... no matching distributions available for your environment:" + indented names.
    m = re.search(r"no matching distributions? available for your environment:\n((?:[ \t]+\S+\n?)+)", output)
    if m:
        for name in m.group(1).split():
            if name not in found:
                found.append(name)
    return found


# --------------------------------------------------------------------------------------------------------------------
# download
# --------------------------------------------------------------------------------------------------------------------
def cmd_download(args: argparse.Namespace) -> int:
    python = parse_python(args.python)
    tags = platform_tags(args.os, args.macos_version, args.glibc)
    markers = marker_environment(args.os, python)
    folder = Path(args.dest).resolve() / f"{args.os}-py{short_python(python)}"
    if folder.is_dir() and any(p.suffix == ".whl" for p in folder.iterdir()):
        raise UserError(f"The folder {folder} already has wheel files.\n"
                        "Use an empty folder (another --dest), or empty this one yourself, so that old files\n"
                        "do not mix with the new download.")
    folder.mkdir(parents=True, exist_ok=True)

    req_files = list(REQ_DAYS_1_4) + ([REQ_VISION] if args.days == "all" else [])
    torch_cpu = args.torch_cpu_index if args.torch_cpu_index is not None else (args.os == "linux")
    if args.constraints == "auto":
        constraints = default_constraints(python, args.days)
    elif args.constraints == "none":
        constraints = None
    else:
        constraints = Path(args.constraints).resolve()
        if not constraints.is_file():
            raise UserError(f"Constraints file not found: {constraints}")

    py_nodot = short_python(python).replace(".", "")
    target = ["--only-binary=:all:", "--python-version", short_python(python), "--implementation", "cp",
              "--abi", f"cp{py_nodot}", "--abi", "abi3", "--abi", "none"]
    for t in tags:
        target += ["--platform", t]
    common = ["download", "--dest", str(folder), "--progress-bar", "off"] + target

    log: list[str] = []
    notes: list[str] = []
    missing: list[str] = []
    started = _dt.datetime.now().astimezone()
    print(f"Target: {args.os}, Python {short_python(python)}, days {args.days}. Folder: {folder}")

    # Step 1 (Linux + vision only): CPU-only PyTorch from the PyTorch index, so pip does not pick the CUDA build.
    # --no-deps: the dependencies of torch come from pypi.org in step 2, so there is one version of each.
    pinned_torch: list[str] = []
    if torch_cpu and args.days == "all":
        step1 = common + ["--no-deps", "--index-url", TORCH_CPU_INDEX] + _torch_lines()
        con1 = ["-c", str(constraints)] if constraints else []
        code, out = run_pip_download(step1 + con1, markers, log)
        if code != 0 and constraints and "403" not in out and "Tunnel connection failed" not in out:
            code, out = run_pip_download(step1, markers, log)
        if code != 0:
            raise UserError(
                f"Could not download the CPU-only PyTorch build from {TORCH_CPU_INDEX}.\n"
                "Your network may block that address. Options:\n"
                "  * allow download.pytorch.org on this machine and run again, or\n"
                "  * add --no-torch-cpu-index to take PyTorch from pypi.org (Linux: the CUDA build, several GB larger).")
        notes.append(f"torch and torchvision came from {TORCH_CPU_INDEX} (CPU-only build).")
        # Pin the exact CPU builds (for example torch==2.15.0+cpu) so step 2 cannot add the CUDA build from pypi.org.
        for w in folder.glob("torch*.whl"):
            name, version = w.name.split("-")[:2]
            if name in ("torch", "torchvision"):
                pinned_torch.append(f"{name}=={version}")

    # Step 2: everything in the requirement files (+ build tools), with the tested versions as constraints.
    reqs: list[str] = []
    for r in req_files:
        reqs += ["-r", r]
    reqs += build_requirements() + pinned_torch
    extra = ["--find-links", str(folder)] if (torch_cpu and args.days == "all") else []
    con = ["-c", str(constraints)] if constraints else []
    code, out = run_pip_download(common + extra + con + reqs, markers, log)
    if code != 0 and constraints:
        first = missing_packages(out)
        notes.append("The tested versions (" + constraints.name + ") did not all resolve for this target"
                     + (f" (no wheel for this target at the tested version: {', '.join(first)})" if first else "")
                     + ". Retried without constraints: pip chose the newest versions that fit.")
        print("\nThe tested versions do not all exist for this target. Retrying without the constraints file ...")
        code, out = run_pip_download(common + extra + reqs, markers, log)
    if code != 0:
        missing = missing_packages(out)
        notes.append("FAILED: pip could not finish. Packages without a usable wheel for this target: "
                     + (", ".join(missing) if missing else "see pip output"))

    write_manifest(folder, args, python, tags, constraints, log, notes, missing, started, ok=(code == 0))
    if code != 0:
        errors = [ln for ln in out.strip().splitlines() if ln.startswith("ERROR")]
        tail = "\n".join((errors or out.strip().splitlines())[-6:])
        raise UserError(
            f"The download for {args.os} / Python {short_python(python)} is NOT complete.\n"
            + (f"No wheel for this target: {', '.join(missing)}.\n" if missing else "")
            + "An offline install needs a wheel for every package. Choose another Python version or day set,\n"
            "or install that package on the laptop from the internet.\n"
            f"Last pip lines:\n{tail}\nDetails are in {folder / 'MANIFEST.txt'}.")

    print_install_help(folder, args, python)
    return 0


def _torch_lines() -> list[str]:
    """`torch...` and `torchvision...` lines from requirements/vision.txt (without comments)."""
    lines = []
    for raw in (REPO / REQ_VISION).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if re.match(r"^(torch|torchvision)\b", line):
            lines.append(line)
    return lines


def write_manifest(folder: Path, args, python, tags, constraints, log, notes, missing, started, ok) -> Path:
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.name != "MANIFEST.txt")
    total = 0
    rows = []
    for p in files:
        size = p.stat().st_size
        total += size
        rows.append(f"{p.name}\t{size}\t{sha256(p)}")
    head = [
        "# PanelGuard offline packages",
        f"status: {'complete' if ok else 'INCOMPLETE'}",
        f"target_os: {args.os}",
        f"python: {short_python(python)}",
        f"days: {args.days}",
        f"platform_tags: {' '.join(tags)}",
        f"constraints: {constraints.relative_to(REPO) if constraints and REPO in constraints.parents else constraints}",
        f"date: {started.isoformat(timespec='seconds')}",
        f"built_on: {sys.platform}, Python {sys.version.split()[0]}",
        f"pip: {pip_version()}",
        f"files: {len(files)}",
        f"total_bytes: {total}",
        f"total_mb: {total / 1e6:.1f}",
    ]
    if missing:
        head.append("no_wheel_for_target: " + ", ".join(missing))
    head += ["", "# notes"] + [f"- {n}" for n in notes or ["none"]]
    head += ["", "# pip commands used (run from the repository root; target markers set as described in the script)"]
    head += log
    head += ["", "# file\tbytes\tsha256"] + rows
    path = folder / "MANIFEST.txt"
    path.write_text("\n".join(head) + "\n", encoding="utf-8")
    print(f"\nWrote {path}: {len(files)} files, {total / 1e6:.1f} MB.")
    return path


def print_install_help(folder: Path, args, python) -> None:
    name = folder.name
    py = short_python(python)
    print("\nDone. Copy the folder to the laptop (for example into the repository as wheelhouse/" + name + ").")
    print("Then, on the laptop, in the repository folder:")
    if args.os == "windows":
        print(f"  py -{py} -m venv .venv")
        print("  .venv\\Scripts\\Activate.ps1")
        print(f"  python scripts\\offline_packages.py install --from wheelhouse\\{name}")
        print("  python scripts\\offline_packages.py check")
    else:
        print(f"  python{py} -m venv .venv")
        print("  source .venv/bin/activate")
        print(f"  python scripts/offline_packages.py install --from wheelhouse/{name}")
        print("  python scripts/offline_packages.py check")


# --------------------------------------------------------------------------------------------------------------------
# install
# --------------------------------------------------------------------------------------------------------------------
def read_manifest_header(folder: Path) -> dict:
    data = {}
    path = folder / "MANIFEST.txt"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                if data:
                    break
                continue
            key, sep, value = line.partition(": ")
            if sep:
                data[key] = value
    return data


def has_vision_wheels(folder: Path) -> bool:
    return any(p.name.lower().startswith("torch-") and p.suffix == ".whl" for p in folder.iterdir())


def install_commands(folder: Path, vision: bool) -> list[list[str]]:
    """The pip commands `install` runs (each one with --no-index: no network)."""
    reqs: list[str] = []
    for r in REQ_DAYS_1_4 + ([REQ_VISION] if vision else []):
        reqs += ["-r", r]
    pip = [sys.executable, "-m", "pip", "install", "--no-index", "--find-links", str(folder)]
    # The editable install builds the `panelguard` project with setuptools. pip builds it in a separate build
    # environment and takes setuptools and wheel from the same folder (--no-index is passed on to that step).
    return [pip + reqs, pip + ["--no-deps", "-e", "."]]


def cmd_install(args: argparse.Namespace) -> int:
    folder = Path(args.from_).resolve()
    if not folder.is_dir():
        raise UserError(f"Folder not found: {folder}\nGive the folder that `download` made, e.g. wheelhouse/windows-py3.12.")
    if not any(p.suffix == ".whl" for p in folder.iterdir()):
        raise UserError(f"No .whl files in {folder}. Run `download` first, or check the folder name.")
    if sys.prefix == getattr(sys, "base_prefix", sys.prefix) and not args.no_venv_check:
        raise UserError("No virtual environment is active. Create and activate one first:\n"
                        "  python -m venv .venv\n"
                        "  Windows PowerShell: .venv\\Scripts\\Activate.ps1    macOS/Linux: source .venv/bin/activate\n"
                        "Then run this command again. (Use --no-venv-check to install into this Python anyway.)")
    head = read_manifest_header(folder)
    here = f"{sys.version_info[0]}.{sys.version_info[1]}"
    if head.get("python") and head["python"] != here:
        raise UserError(f"This folder is for Python {head['python']}, but this Python is {here}.\n"
                        f"Create the virtual environment with Python {head['python']}, or download a folder for {here}.")
    if head.get("status") == "INCOMPLETE":
        print("WARNING: MANIFEST.txt says this folder is INCOMPLETE. The install may fail. See the notes in MANIFEST.txt.")

    vision = has_vision_wheels(folder)
    if not vision:
        print("No PyTorch wheels in this folder: installing Days 1-4 only (requirements/vision.txt is skipped).")
    for cmd in install_commands(folder, vision):
        print("\n$ " + " ".join(_quote(c) for c in cmd[2:]), flush=True)
        code = subprocess.call(cmd, cwd=str(REPO))
        if code != 0:
            raise UserError("pip install stopped with an error (see the lines above).\n"
                            "Usual reasons: the folder is for another operating system or Python version, "
                            "or a package has no wheel in the folder.")
    print("\nInstalled. Next: python scripts/offline_packages.py check")
    return 0


# --------------------------------------------------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------------------------------------------------
def cmd_check(args: argparse.Namespace) -> int:
    v = sys.version_info
    ok = SUPPORTED_PYTHON[0] <= (v[0], v[1]) <= SUPPORTED_PYTHON[1]
    print(f"Python {v[0]}.{v[1]}.{v[2]} at {sys.executable}")
    print("Supported version (3.11 to 3.13): " + ("yes" if ok else "NO - use Python 3.11, 3.12 or 3.13"))
    print("Virtual environment active: " + ("yes" if sys.prefix != getattr(sys, "base_prefix", sys.prefix) else "no"))
    print("\n$ python -m pytest tests/common -q", flush=True)
    code = subprocess.call([sys.executable, "-m", "pytest", "tests/common", "-q"], cwd=str(REPO))
    if code != 0:
        print("\nThe tests did not pass. If pytest is missing, run `install` first.")
        return 1
    return 0 if ok else 1


# --------------------------------------------------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="offline_packages.py", description="Offline Python packages for the PanelGuard labs.")
    sub = p.add_subparsers(dest="command")

    d = sub.add_parser("download", help="download wheels for one target OS and Python version (needs internet)")
    d.add_argument("--os", required=True, choices=OS_CHOICES, help="target operating system")
    d.add_argument("--python", default="3.12", help="target Python version, e.g. 3.12 (default)")
    d.add_argument("--days", default="all", choices=("all", "1-4"), help="'1-4' leaves out requirements/vision.txt")
    d.add_argument("--dest", default="wheelhouse", help="parent folder (default: wheelhouse)")
    d.add_argument("--constraints", default="auto",
                   help="'auto' = matching requirements/tested file (default), 'none', or a file path")
    d.add_argument("--macos-version", default=None,
                   help="oldest macOS the laptops run (default 14.0 for macos-arm, 12.0 for macos-intel)")
    d.add_argument("--glibc", default="2.28", help="oldest glibc on Linux laptops (default 2.28)")
    g = d.add_mutually_exclusive_group()
    g.add_argument("--torch-cpu-index", dest="torch_cpu_index", action="store_true", default=None,
                   help=f"take torch/torchvision from {TORCH_CPU_INDEX} (default for --os linux)")
    g.add_argument("--no-torch-cpu-index", dest="torch_cpu_index", action="store_false",
                   help="take torch/torchvision from pypi.org (Linux: CUDA build, much larger)")

    i = sub.add_parser("install", help="install from a downloaded folder into the active environment (no network)")
    i.add_argument("--from", dest="from_", required=True, help="the folder made by `download`")
    i.add_argument("--no-venv-check", action="store_true", help="allow installing without an active virtual environment")

    sub.add_parser("check", help="print the Python version and run the common tests")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2
    try:
        return {"download": cmd_download, "install": cmd_install, "check": cmd_check}[args.command](args)
    except UserError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
