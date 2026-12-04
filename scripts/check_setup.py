"""Check that a laptop is ready for the PanelGuard labs. Prints PASS, FAIL, WARN or SKIP for each item.

    python scripts/check_setup.py                 # all five days
    python scripts/check_setup.py --day 1         # only what Day 1 needs (also: --day 1-4, --day all)
    python scripts/check_setup.py --day 2 --azure # also check the Azure tools (az, Bicep, azd)
    python scripts/check_setup.py --no-smoke      # skip the short lab test runs (faster)
    python scripts/check_setup.py --network       # also check that the course hosts can be reached

Run it from the repository folder, with the virtual environment active.

Result meanings:
    PASS  the item is ready.
    FAIL  a required item is not ready. The script ends with exit code 1. The line says what to do.
    WARN  an optional item is not ready. The labs can still run. The line says what to do.
    SKIP  the item was not checked (for example, the smoke test of a day whose packages are missing).

Exit code 0 means every required item passed. The checks use only the Python standard library, so the script runs
before any package is installed. The smoke tests call pytest in a separate process. Works on Windows, macOS and Linux.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import importlib.util
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SUPPORTED_PYTHON = ((3, 11), (3, 13))  # inclusive; the same range as scripts/offline_packages.py and SETUP.md
RECOMMENDED_PYTHON = (3, 12)

# Requirements files each day needs. Each file includes base.txt through "-r base.txt".
DAY_REQUIREMENTS = {
    1: ["requirements/dev.txt"],
    2: ["requirements/dev.txt", "requirements/rag.txt"],
    3: ["requirements/dev.txt", "requirements/rag.txt", "requirements/agents.txt"],
    4: ["requirements/dev.txt", "requirements/rag.txt", "requirements/agents.txt"],
    5: ["requirements/dev.txt", "requirements/vision.txt"],
}

# One short lab test per day (each runs in a few seconds) and the modules that must import for that day.
# The import check finds broken binary packages, for example a PyTorch that cannot load its DLLs on Windows.
SMOKE = {
    1: ("labs/day1/m1_problem_framing", ["pydantic", "PIL", "pg_common"]),
    2: ("labs/day2/m1_ingestion_chunking", ["pdfplumber", "pypdf", "pg_rag"]),
    3: ("labs/day3/m1_mcp_tools", ["mcp", "agent_framework", "pg_mcp", "pg_agents"]),
    4: ("labs/day4/m2_skills", ["jsonschema", "pg_agents.skills"]),
    5: ("labs/day5/m1_data_quality", ["torch", "torchvision", "timm", "onnxruntime", "pg_vision"]),
}

# Files the labs read. They are in the repository; `python scripts/build_world.py` rebuilds them.
DATA_FILES = [
    "data/world/ops.sqlite",
    "data/world/corpus/index.json",
    "data/world/questions_dev.jsonl",
    "data/world/questions_heldout.jsonl",
    "data/world/recorded_results.jsonl",
]

# Local ports the labs use: 8080 inference service (Day 5), 8081 knowledge API (Day 2) and review console (Day 5),
# 8765 MCP server over HTTP (Day 3, optional step).
LAB_PORTS = [8080, 8081, 8765]

# Hosts a laptop needs during setup (packages, code, Copilot) and for the optional Azure path.
SETUP_HOSTS = ["pypi.org", "files.pythonhosted.org", "github.com", "api.github.com", "api.githubcopilot.com"]
AZURE_HOSTS = ["login.microsoftonline.com", "management.azure.com"]


@dataclass
class Result:
    status: str  # PASS, FAIL, WARN, SKIP
    item: str
    detail: str = ""


# --------------------------------------------------------------------------------------------------------------------
# Requirement files and version ranges (standard library only, so no `packaging` import)
# --------------------------------------------------------------------------------------------------------------------
_REQ_LINE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*([^;#]*)")


def read_requirements(rel_path: str, _seen: set | None = None) -> dict[str, str]:
    """Return {distribution name: version specifier} for a requirements file, following `-r` includes."""
    seen = _seen if _seen is not None else set()
    path = (REPO / rel_path).resolve()
    if path in seen:
        return {}
    seen.add(path)
    out: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("-r ", "--requirement ")):
            inc = line.split(None, 1)[1].strip()
            out.update(read_requirements(str(path.parent.relative_to(REPO) / inc), seen))
            continue
        if line.startswith("-"):
            continue  # other pip options (index URLs and so on)
        m = _REQ_LINE.match(line)
        if m:
            out[m.group(1)] = m.group(3).strip()
    return out


def requirements_for_days(days: list[int]) -> dict[str, str]:
    files: list[str] = []
    for d in days:
        files += [f for f in DAY_REQUIREMENTS[d] if f not in files]
    out: dict[str, str] = {}
    for f in files:
        out.update(read_requirements(f))
    return out


def version_tuple(v: str) -> tuple[int, ...]:
    """'2.15.0+cpu' -> (2, 15, 0). Pre-release letters end the number part ('1.0rc1' -> (1, 0))."""
    parts = []
    for piece in re.split(r"[.+-]", v):
        m = re.match(r"\d+", piece)
        if not m:
            break
        parts.append(int(m.group()))
        if m.end() != len(piece):
            break
    return tuple(parts)


def _cmp(a: tuple[int, ...], b: tuple[int, ...]) -> int:
    n = max(len(a), len(b))
    a, b = a + (0,) * (n - len(a)), b + (0,) * (n - len(b))
    return (a > b) - (a < b)


def satisfies(version: str, spec: str) -> bool:
    """True when `version` meets every clause of `spec`, for example '>=2.4,<3'. Supports >=, <=, >, <, ==, !=."""
    have = version_tuple(version)
    for clause in [c.strip() for c in spec.split(",") if c.strip()]:
        m = re.match(r"(>=|<=|==|!=|~=|>|<)\s*(.+)", clause)
        if not m:
            continue
        op, want_s = m.groups()
        if want_s.endswith(".*"):
            want = version_tuple(want_s[:-2])
            same = have[: len(want)] == want
            if (op == "==" and not same) or (op == "!=" and same):
                return False
            continue
        want = version_tuple(want_s)
        c = _cmp(have, want)
        ok = {">=": c >= 0, "<=": c <= 0, ">": c > 0, "<": c < 0, "==": c == 0, "!=": c != 0,
              "~=": c >= 0 and have[: max(1, len(want) - 1)] == want[: max(1, len(want) - 1)]}[op]
        if not ok:
            return False
    return True


# --------------------------------------------------------------------------------------------------------------------
# Single checks
# --------------------------------------------------------------------------------------------------------------------
def check_python(version_info=None) -> Result:
    v = version_info or sys.version_info
    text = f"{v[0]}.{v[1]}.{v[2]}"
    lo, hi = SUPPORTED_PYTHON
    if not (lo <= (v[0], v[1]) <= hi):
        return Result("FAIL", "Python version", f"{text}: install Python 3.11, 3.12 or 3.13 (3.12 recommended), "
                                                f"then create the virtual environment again")
    if (v[0], v[1]) != RECOMMENDED_PYTHON:
        return Result("PASS", "Python version", f"{text} (supported; 3.12 is the recommended version)")
    return Result("PASS", "Python version", text)


def check_venv() -> Result:
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if in_venv:
        return Result("PASS", "Virtual environment", sys.prefix)
    return Result("WARN", "Virtual environment", "no virtual environment is active: activate .venv first "
                                                 "(PARTICIPANT_SETUP.md, section C)")


def check_command(name: str, item: str, args: list[str], required: bool, hint: str) -> Result:
    exe = shutil.which(name)
    if not exe:
        return Result("FAIL" if required else "WARN", item, f"`{name}` not found on PATH: {hint}")
    try:
        out = subprocess.run([exe, *args], capture_output=True, text=True, timeout=60)
        first = (out.stdout or out.stderr).strip().splitlines()
        text = first[0] if first else "found"
    except (OSError, subprocess.SubprocessError) as e:  # pragma: no cover - depends on the machine
        return Result("FAIL" if required else "WARN", item, f"`{name}` found but did not run: {e}")
    return Result("PASS", item, text[:90])


def check_editable_install() -> Result:
    spec = importlib.util.find_spec("pg_common")
    if spec is None:
        return Result("FAIL", "PanelGuard package (pg_common)",
                      "not importable: run `python -m pip install -e . --no-deps` in the repository folder")
    return Result("PASS", "PanelGuard package (pg_common)", str(Path(spec.origin or "").parent))


def check_data() -> Result:
    missing = [f for f in DATA_FILES if not (REPO / f).is_file()]
    if missing:
        return Result("FAIL", "Reference data (data/world)",
                      f"missing {', '.join(missing)}: run `python scripts/build_world.py`")
    return Result("PASS", "Reference data (data/world)", f"{len(DATA_FILES)} files present")


def check_packages(day: int) -> Result:
    wanted = requirements_for_days([day])
    problems = []
    for name, spec in sorted(wanted.items(), key=lambda kv: kv[0].lower()):
        try:
            have = md.version(name)
        except md.PackageNotFoundError:
            problems.append(f"{name} missing")
            continue
        if spec and not satisfies(have, spec):
            problems.append(f"{name} {have} (needs {spec})")
    files = " ".join(f"-r {f}" for f in DAY_REQUIREMENTS[day])
    if problems:
        shown = "; ".join(problems[:4]) + (f"; and {len(problems) - 4} more" if len(problems) > 4 else "")
        return Result("FAIL", f"Day {day} packages", f"{shown}. Fix: python -m pip install {files}")
    return Result("PASS", f"Day {day} packages", f"{len(wanted)} packages")


def _clean_env(tmp: str) -> dict:
    env = dict(os.environ)
    env.pop("PG_LAB_TARGET", None)  # smoke tests check the reference solutions, not the participant's starter
    env["PG_STATE_DIR"] = str(Path(tmp) / ".state")
    env["PG_AUDIT_PATH"] = str(Path(tmp) / ".audit" / "audit.jsonl")
    env["PG_TRACE_DIR"] = str(Path(tmp) / ".traces")
    env["PYTHONPATH"] = str(REPO / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


def check_imports(day: int, timeout: int = 300) -> Result:
    modules = SMOKE[day][1]
    code = "import importlib, sys\nfor m in sys.argv[1:]:\n    importlib.import_module(m)\n"
    with tempfile.TemporaryDirectory() as tmp:
        try:
            out = subprocess.run([sys.executable, "-c", code, *modules], cwd=str(REPO), env=_clean_env(tmp),
                                 capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return Result("FAIL", f"Day {day} imports", f"took more than {timeout} s")
    if out.returncode != 0:
        last = (out.stderr.strip().splitlines() or ["unknown error"])[-1]
        return Result("FAIL", f"Day {day} imports", f"{last[:160]}. See the troubleshooting table")
    return Result("PASS", f"Day {day} imports", ", ".join(modules))


def check_smoke(day: int, timeout: int = 600) -> Result:
    target = SMOKE[day][0]
    with tempfile.TemporaryDirectory() as tmp:
        start = time.monotonic()
        try:
            out = subprocess.run([sys.executable, "-m", "pytest", target, "-q", "-x", "-p", "no:cacheprovider"],
                                 cwd=str(REPO), env=_clean_env(tmp), capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return Result("FAIL", f"Day {day} smoke test", f"{target}: took more than {timeout} s")
        secs = time.monotonic() - start
    lines = [ln for ln in out.stdout.strip().splitlines() if ln.strip()]
    summary = lines[-1] if lines else (out.stderr.strip().splitlines() or ["no output"])[-1]
    if out.returncode != 0:
        return Result("FAIL", f"Day {day} smoke test",
                      f"{target}: {summary[:120]}. Run `python -m pytest {target} -q` to see the error")
    return Result("PASS", f"Day {day} smoke test", f"{target}: {summary} ({secs:.0f} s)")


def check_port(port: int) -> Result:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
    except OSError:
        return Result("WARN", f"Port {port} free", f"another program uses port {port}: stop it, or start the lab "
                                                   f"server with another port (for example --port {port + 10})")
    finally:
        s.close()
    return Result("PASS", f"Port {port} free")


def check_windows_long_paths() -> Result:
    if os.name != "nt":
        return Result("SKIP", "Windows long paths", "not Windows")
    try:  # pragma: no cover - Windows only
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as k:
            value, _ = winreg.QueryValueEx(k, "LongPathsEnabled")
    except OSError:  # pragma: no cover
        value = 0
    if value == 1:  # pragma: no cover
        return Result("PASS", "Windows long paths", "enabled")
    hint = "disabled: keep the repository in a short folder such as C:\\src\\panelguard-azure"
    if len(str(REPO)) > 60:
        hint += f" (this folder is {len(str(REPO))} characters long)"
    return Result("WARN", "Windows long paths", hint)


def check_host(host: str, timeout: float = 5.0) -> Result:
    """HTTPS reachability. Uses the proxy settings from HTTPS_PROXY / the system, like pip does."""
    import urllib.error
    import urllib.request

    try:
        urllib.request.urlopen(urllib.request.Request(f"https://{host}/", method="HEAD"), timeout=timeout)
    except urllib.error.HTTPError:
        pass  # the server answered (for example 403 or 404): the network path works
    except Exception as e:  # noqa: BLE001 - any network error means "not reachable"
        reason = getattr(e, "reason", e)
        return Result("WARN", f"Reach {host}", f"{reason}. Ask IT to allow it, or set HTTPS_PROXY")
    return Result("PASS", f"Reach {host}")


def check_az_login() -> Result:
    exe = shutil.which("az")
    if not exe:
        return Result("SKIP", "Azure sign-in", "az not installed")
    out = subprocess.run([exe, "account", "show", "--query", "name", "-o", "tsv"], capture_output=True, text=True,
                         timeout=60)
    if out.returncode != 0:
        return Result("WARN", "Azure sign-in", "not signed in: run `az login`")
    return Result("PASS", "Azure sign-in", f"subscription: {out.stdout.strip()}")


# --------------------------------------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------------------------------------
def parse_days(value: str) -> list[int]:
    v = value.strip().lower()
    if v == "all":
        return [1, 2, 3, 4, 5]
    m = re.fullmatch(r"([1-5])(?:-([1-5]))?", v)
    if not m:
        raise argparse.ArgumentTypeError("use a day number 1 to 5, a range such as 1-4, or 'all'")
    lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
    if hi < lo:
        raise argparse.ArgumentTypeError("the range must go from the lower day to the higher day")
    return list(range(lo, hi + 1))


def run_checks(days: list[int], smoke: bool = True, azure: bool = False, network: bool = False) -> list[Result]:
    results = [check_python(), check_venv(),
               check_command("git", "Git", ["--version"], True, "install Git from https://git-scm.com"),
               check_editable_install(), check_data()]
    for day in days:
        pk = check_packages(day)
        results.append(pk)
        if not smoke:
            continue
        if pk.status != "PASS":
            results.append(Result("SKIP", f"Day {day} smoke test", "packages missing (see above)"))
            continue
        imp = check_imports(day)
        results.append(imp)
        results.append(check_smoke(day) if imp.status == "PASS"
                       else Result("SKIP", f"Day {day} smoke test", "imports failed (see above)"))
    results += [check_port(p) for p in LAB_PORTS]
    results.append(check_windows_long_paths())
    results.append(check_command("code", "VS Code command `code`", ["--version"], False,
                                 "optional; in VS Code run 'Shell Command: Install code command in PATH'"))
    if azure:
        results.append(check_command("az", "Azure CLI (az)", ["version", "--query", '"azure-cli"', "-o", "tsv"], True,
                                     "install the Azure CLI (PARTICIPANT_SETUP.md, section H)"))
        results.append(check_command("azd", "Azure Developer CLI (azd)", ["version"], True,
                                     "install azd (PARTICIPANT_SETUP.md, section H)"))
        if shutil.which("az"):
            results.append(check_command("az", "Bicep (az bicep)", ["bicep", "version"], True, "run `az bicep install`"))
        results.append(check_az_login())
    if network:
        results += [check_host(h) for h in SETUP_HOSTS + (AZURE_HOSTS if azure else [])]
    return results


def print_results(results: list[Result], stream=None) -> None:
    stream = stream or sys.stdout
    width = max(len(r.item) for r in results)
    for r in results:
        print(f"{r.status:<5} {r.item:<{width}}  {r.detail}".rstrip(), file=stream)


def summary(results: list[Result]) -> tuple[int, str]:
    fails = [r for r in results if r.status == "FAIL"]
    warns = [r for r in results if r.status == "WARN"]
    if fails:
        return 1, f"RESULT: FAIL ({len(fails)} required item(s) failed, {len(warns)} warning(s))"
    return 0, f"RESULT: PASS (all required items passed, {len(warns)} warning(s))"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="check_setup.py", description="Check a laptop for the PanelGuard labs.")
    p.add_argument("--day", type=parse_days, default=[1, 2, 3, 4, 5], metavar="N",
                   help="check only what day N needs: 1 to 5, a range such as 1-4, or 'all' (default)")
    p.add_argument("--azure", action="store_true", help="also check az, Bicep, azd and the Azure sign-in")
    p.add_argument("--network", action="store_true", help="also check that the setup hosts can be reached over HTTPS")
    p.add_argument("--no-smoke", action="store_true", help="skip the import checks and the short lab test runs")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(f"PanelGuard setup check: days {', '.join(map(str, args.day))}; repository {REPO}")
    print(f"Python: {sys.executable}\n", flush=True)
    results = run_checks(args.day, smoke=not args.no_smoke, azure=args.azure, network=args.network)
    print_results(results)
    code, line = summary(results)
    print("\n" + line)
    return code


if __name__ == "__main__":
    sys.exit(main())
