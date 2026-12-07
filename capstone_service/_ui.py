"""Plain-language console output and friendly errors for every command.

Rules: ASCII only (Windows consoles), no tracebacks for mistakes a user can fix, every error says what to do.
"""
from __future__ import annotations

import os
import sys
import time
import traceback


class UserError(Exception):
    """A mistake the user can fix. The message is shown as-is, without a traceback."""


def _ascii(text: str) -> str:
    return str(text).encode("ascii", "replace").decode("ascii")


def say(text: str = "", indent: int = 0) -> None:
    pad = " " * indent
    for line in str(text).splitlines() or [""]:
        print(_ascii(pad + line), flush=True)


def title(text: str) -> None:
    say("")
    say(text)
    say("-" * min(len(text), 100))


def step(text: str) -> None:
    say("> " + text)


def next_steps(*lines: str) -> None:
    say("")
    say("What to do next:")
    for line in lines:
        say("  - " + line)


def duration(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    if seconds < 60:
        return f"{seconds} s"
    m, s = divmod(seconds, 60)
    if m < 60:
        return f"{m} min {s:02d} s"
    h, m = divmod(m, 60)
    return f"{h} h {m:02d} min"


def about_minutes(seconds: float) -> str:
    """Rough human estimate: 'under a minute', 'about 3 minutes'."""
    if seconds < 45:
        return "under a minute"
    minutes = max(1, int(round(seconds / 60)))
    return f"about {minutes} minute" + ("s" if minutes != 1 else "")


def size_text(n_bytes: float) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if n_bytes < 1024 or unit == "GB":
            return f"{n_bytes:.0f} {unit}" if unit == "bytes" else f"{n_bytes:.1f} {unit}"
        n_bytes /= 1024
    return f"{n_bytes:.1f} GB"


class Timer:
    def __init__(self) -> None:
        self.t0 = time.time()

    @property
    def seconds(self) -> float:
        return time.time() - self.t0


def show_path(p) -> str:
    """A path as the user would type it: relative to the current folder when it is inside it."""
    p = os.path.abspath(str(p))
    try:
        rel = os.path.relpath(p)
        if not rel.startswith(".."):
            return rel
    except ValueError:  # different drive on Windows
        pass
    return p


def entry(main, argv=None) -> int:
    """Run a command's main(argv) with friendly errors. Returns the process exit code."""
    try:
        sys.stdout.reconfigure(errors="replace")  # never crash on an odd character in a path
    except Exception:
        pass
    try:
        main(argv)
        return 0
    except UserError as e:
        say("")
        say("STOPPED: " + str(e))
        return 2
    except KeyboardInterrupt:
        say("")
        say("Stopped by you (Ctrl+C). Nothing was half-written to runs/experiments.csv.")
        return 130
    except MemoryError:
        say("")
        say("STOPPED: the laptop ran out of memory. Close other programs and run again.")
        return 3
    except Exception:
        say("")
        say("UNEXPECTED ERROR. This may be a bug in the course tools, not your mistake.")
        say("Look up the last line below in the roadmap, section 12 (FAQ and troubleshooting). If it is not there,")
        say("open an issue in the course repository with everything below this line:")
        say(_ascii(traceback.format_exc()))
        return 1
