"""Check that this laptop is ready: Python packages, the world folder, and the environment. Writes nothing.

Usage (from the repository root):
  python -m capstone_service.build.check_setup
  python -m capstone_service.build.check_setup --world PATH     (another world folder)
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path

from capstone_service._ui import UserError, entry, next_steps, say, show_path, title

PACKAGES = [("numpy", "numpy"), ("pydantic", "pydantic"), ("anyio", "anyio"), ("mcp", "mcp"),
            ("langgraph", "langgraph"), ("langgraph.checkpoint.sqlite", "langgraph-checkpoint-sqlite"),
            ("qdrant_client", "qdrant-client")]


def _version(pip_name):
    try:
        from importlib.metadata import version

        return version(pip_name)
    except Exception:
        return ""


def _check_packages() -> list[str]:
    problems = []
    for mod, pip_name in PACKAGES:
        try:
            importlib.import_module(mod)
            say(f"  OK       {pip_name:28s} {_version(pip_name)}")
        except Exception as e:
            say(f"  MISSING  {pip_name} ({type(e).__name__})")
            problems.append(f"Install the packages: pip install -r capstone_service/requirements.txt ({pip_name} is "
                            "missing)")
    if not problems:
        try:
            from qdrant_client import QdrantClient

            QdrantClient(":memory:").close()
            say("  OK       local Qdrant (in memory, no server) starts")
        except Exception as e:
            problems.append(f"Local Qdrant does not start: {type(e).__name__}: {e}")
    return problems


def diagnose_world(path):
    """(world folder, "") or (None, what to do)."""
    p = Path(str(path)).expanduser()
    if not p.is_dir():
        return None, f"The folder {show_path(p)} does not exist. Use capstone_service/world (the default)."
    if (p / "world" / "MANIFEST.json").is_file():
        return None, f"This is the folder above the world. Use {show_path(p / 'world')}."
    if not (p / "MANIFEST.json").is_file():
        return None, (f"{show_path(p)} has no MANIFEST.json, so it is not a world folder. Use capstone_service/world, "
                      "or generate it again: python -m capstone_service.worldgen")
    return p, ""


def _check_world(path) -> list[str]:
    root, problem = diagnose_world(path)
    if root is None:
        say("  PROBLEM  " + problem)
        return [problem]
    man = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    say(f"  Folder   {show_path(root)}")
    problems = []
    missing = [rel for rel in man["files"] if not (root / rel).is_file()]
    if missing:
        problems.append(f"{len(missing)} file(s) of the world are missing (first: {missing[0]}). Run: git checkout -- "
                        "capstone_service/world   (or python -m capstone_service.worldgen)")
    try:
        con = sqlite3.connect("file:" + (root / "systems" / "service.db").as_posix() + "?mode=ro", uri=True)
        n = con.execute("SELECT COUNT(*) FROM machines").fetchone()[0]
        con.close()
        say(f"  OK       live systems database opens ({n} machines)")
    except Exception as e:
        problems.append(f"systems/service.db does not open ({type(e).__name__}). Run: git checkout -- "
                        "capstone_service/world")
    if not problems:
        say(f"  OK       {man['documents']} documents, {man['reports']} service reports, {man['dev_tickets']} "
            f"development tickets, {man['final_tickets']} sealed final tickets")
    for p in problems:
        say("  PROBLEM  " + p)
    return problems


def _check_model_mode() -> list[str]:
    mode = os.environ.get("CAPSTONE_MODEL", "offline").lower()
    if mode != "azure":
        say("  OK       offline mode (the default): no cloud account and no network needed")
        return []
    need = ["AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_CHAT_DEPLOYMENT", "AZURE_OPENAI_EMBED_DEPLOYMENT"]
    missing = [v for v in need if not os.environ.get(v)]
    say("  NOTE     Azure OpenAI mode (CAPSTONE_MODEL=azure)")
    if missing:
        return [f"Azure mode needs {', '.join(missing)} (see the roadmap, section 2.5), or unset CAPSTONE_MODEL to "
                "work offline."]
    say("  OK       Azure variables are set (key: " + ("AZURE_OPENAI_API_KEY" if os.environ.get(
        "AZURE_OPENAI_API_KEY") else "none, Entra sign-in with az login") + ")")
    return []


def _windows_long_paths() -> bool | None:
    try:
        import winreg

        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem")
        return bool(winreg.QueryValueEx(k, "LongPathsEnabled")[0])
    except Exception:
        return None


def _memory_gb() -> float | None:
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                            ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total / 1e9
        if sys.platform == "darwin":
            import subprocess

            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) / 1e9
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) / 1e6
    except Exception:
        return None


def _check_environment() -> list[str]:
    """Typical laptop problems, each with its fix. Warnings only; real blockers are returned as problems."""
    problems = []
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if in_venv:
        say(f"  OK       running inside a virtual environment ({show_path(sys.prefix)})")
    else:
        say("  WARN     not inside a virtual environment. Activate it first:")
        say("           Windows PowerShell: .venv\\Scripts\\Activate.ps1   macOS/Linux: source .venv/bin/activate")
        if os.name == "nt":
            say("           If PowerShell says 'running scripts is disabled on this system', run once:")
            say("           Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   (answer Y), then activate again.")
    if os.name == "nt":
        say("  NOTE     on Windows, if 'python' is not found or opens the Microsoft Store, use 'py' instead")
        say("           (py -m venv .venv), then inside the activated venv 'python' works.")
        lp = _windows_long_paths()
        repo = str(Path.cwd())
        if lp is False and len(repo) > 80:
            say(f"  WARN     long Windows paths are off and this folder path is {len(repo)} characters long. Move the")
            say("           repository to a short path such as C:\\work\\course, or enable long paths (admin PowerShell):")
            say("           New-ItemProperty -Path HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem "
                "-Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force")
        else:
            say("  OK       path length is fine")
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    say(f"  {'OK      ' if proxy else 'NOTE    '} HTTPS proxy {'set: ' + proxy if proxy else 'not set'}"
        + ("" if proxy else " (only needed if pip fails behind a company network; see the roadmap, section 12.1)"))
    if proxy and not (os.environ.get("NO_PROXY") or os.environ.get("no_proxy")):
        say("  NOTE     NO_PROXY is not set. Local calls do not use the network, so this is fine for the capstone.")
    mem = _memory_gb()
    if mem is None:
        say("  NOTE     could not read the memory size")
    elif mem < 6:
        say(f"  WARN     {mem:.1f} GB memory. Close other programs while a run is going.")
    else:
        say(f"  OK       {mem:.1f} GB memory")
    cores = os.cpu_count() or 1
    if cores < 4:
        say(f"  NOTE     {cores} CPU cores: one run of the 64 development tickets takes about 10 to 20 seconds, "
            "plus about 5 seconds the first time an index is built.")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.check_setup", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--world", default=str(Path(__file__).resolve().parents[1] / "world"),
                    help="the world folder (default capstone_service/world)")
    a = ap.parse_args(argv)
    title("Capstone service assistant: setup check (this writes nothing)")
    say(f"Python {platform.python_version()} on {platform.system()} {platform.release()}, "
        f"{os.cpu_count()} CPU core(s)")
    problems = []
    if sys.version_info < (3, 10):
        problems.append("Python 3.10 or newer is needed. Install a newer Python and create the virtual environment "
                        "again.")
    say("")
    say("1. Python packages")
    problems += _check_packages()
    say("")
    say("2. The world (documents, live systems, tickets)")
    problems += _check_world(a.world)
    say("")
    say("3. Models")
    problems += _check_model_mode()
    say("")
    say("4. Environment")
    problems += _check_environment()
    say("")
    say("5. Disk space")
    free = shutil.disk_usage(Path.cwd()).free / 1e9
    say(f"  {'OK      ' if free > 0.5 else 'LOW     '} {free:.1f} GB free here (runs/ needs less than 100 MB)")
    say("")
    if problems:
        say(f"RESULT: {len(problems)} problem(s) to fix. Each line marked PROBLEM or MISSING says what to do; the "
            "same problems are explained in the roadmap, sections 12.1 and 12.2.")
        raise UserError("Setup is not ready yet. Fix the problems above and run this check again.")
    say("RESULT: all checks passed. This laptop is ready.")
    next_steps("See the stages:  python -m capstone_service.build.status",
               "Start with stage S1: capstone_service/build/stages/01_ingest/README.md")


if __name__ == "__main__":
    sys.exit(entry(main))
