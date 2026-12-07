"""Shared machinery of the stage checks: load the stage file, make toy data, run the checks, report.

Every check raises Fail("what is wrong and what to do"). A stage function that still raises NotImplementedError is
reported as "to do". A crash inside the stage code is reported in one line, never as a long traceback.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import time
import traceback
from pathlib import Path

from capstone_service.given import StageError, world_dir

PIPELINE = "capstone_service.build.pipeline"
EXPECTED = Path(__file__).resolve().parent / "expected"


class Fail(Exception):
    """A check found a problem. The text says what is wrong."""


class Skip(Exception):
    """A check cannot run here; not a failure."""


def load_stage(module: str, package: str | None = None, file: str | None = None):
    """Import the stage module of your pipeline (or of another package), or a file loaded as part of it."""
    package = package or PIPELINE
    if file:
        path = Path(file).resolve()
        importlib.import_module(package)
        name = f"{package}._checked_{path.stem.replace('.', '_')}"
        if path.is_dir():
            spec = importlib.util.spec_from_file_location(name, path / "__init__.py",
                                                          submodule_search_locations=[str(path)])
        else:
            spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod
    return importlib.import_module(f"{package}.{module}")


def sibling(m, module: str):
    """Another stage module of the same package as m (your S2 when m is your S3)."""
    pkg = m.__name__.rsplit(".", 1)[0]
    return importlib.import_module(f"{pkg}.{module}")


def call(mod, name, *args, **kwargs):
    """Call a stage function; a crash becomes a Fail with one clear line."""
    fn = mod
    for part in name.split("."):
        fn = getattr(fn, part, None)
    if not callable(fn):
        raise Fail(f"There is no function {name}(). Keep the names of the contract.")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args, **kwargs)
    except (NotImplementedError, StageError, Fail, Skip):
        raise
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        where = next((f"{Path(f.filename).name} line {f.lineno}" for f in reversed(tb)
                      if "checks" not in Path(f.filename).parts), "")
        raise Fail(f"{name}() stopped with {type(e).__name__}: {e}" + (f" ({where})" if where else "")) from None


def need(mod, attr, stage):
    """A contract item that is not a function (a class or constant): 'to do' while it is None."""
    v = getattr(mod, attr, None)
    if v is None:
        raise NotImplementedError(f"{stage} {attr}")
    return v


def expected(name: str):
    return json.loads((EXPECTED / f"{name}.json").read_text(encoding="utf-8"))


def short(text, n=70) -> str:
    t = " ".join(str(text).split())
    return t if len(t) <= n else t[:n - 3] + "..."


# ------------------------------------------------------------------------------------------------ toy data
TOY_DOCS = {
    "SM-T1_revB.md": """---
doc_id: SM-T1
revision: B
title: Service manual T1
doc_type: service_manual
status: current
models: [T1]
variants: [F, V]
controllers: [K4, K5]
serial_from:
serial_to:
effective: 2024-01-01
---

# Service manual T1

Short intro.

## 1 Safety

Read the whole procedure before you start. Every procedure lists its own safety steps at the top.

## 2 Data

### 2.1 Oil

| Item | T1F | T1V |
|---|---|---|
| Oil can | 1111-0001 | 1111-0002 |

## 5 Oil system

### 5.2 Replace the valve element

Use this procedure when the oil temperature swings.

> WARNING: Stop the machine and lock out and tag out the main isolator before you start the work.

Machines from serial 50000 onwards have the new housing. On these machines

<!-- page 3 -->
Halden Air. SM-T1 rev B. Service manual T1. Page 3.

use valve element 2222-0009 instead of the part in the table above.

1. Remove the cover.
2. Fit the new element.
""",
    "SM-T1_revA.md": """---
doc_id: SM-T1
revision: A
title: Service manual T1
doc_type: service_manual
status: retired
models: [T1]
variants: [F, V]
controllers: [K4, K5]
serial_from:
serial_to:
effective: 2022-01-01
---

# Service manual T1

This revision is withdrawn. Use revision B.
""",
    "CM-T4_revC.md": """---
doc_id: CM-T4
revision: C
title: Controller manual T4
doc_type: controller_manual
status: current
models: []
variants: []
controllers: [K4]
serial_from:
serial_to:
effective: 2024-02-01
---

# Controller manual T4

## 3 Troubleshooting

### 3.1 E-100 Something high

Alarm E-100: something high. Users often report the machine runs hot.

| Code | Alarm | Pattern | Cause | Action | See |
|---|---|---|---|---|---|
| E-100 | Something high | pattern one here | Cause one | Dispatch technician with part | Service manual 5.2 |
| E-100 | Something high | pattern two here | Cause two | Remote advice to site staff | Service manual 4.2 |
| E-200 | Other alarm | pattern three is a longer line of words | Cause three | Remote advice to site staff | Service manual 4.3 |
| E-300 | Third alarm | pattern four is also a longer line of words | Cause four | Escalate to engineering | Service manual 9.1 |
""",
    "reports/SR-0001.md": """---
doc_id: SR-0001
revision: 1
title: Service report SR-0001
doc_type: service_report
status: current
models: [T1]
variants: [V]
controllers: [K5]
serial_from: 51234
serial_to: 51234
effective: 2025-01-01
---

# Service report SR-0001

E-100 again. Oil temp hunting, changed the element. -jp
""",
}


def make_toy_docs(root: Path) -> Path:
    for name, text in TOY_DOCS.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


# ---------------------------------------------------------------------------------------------------- runner
class Context:
    def __init__(self, world: str | None):
        self.tmp = Path(tempfile.mkdtemp(prefix="capstone_check_"))
        self.world = world_dir(world or None)
        self.cache: dict = {}

    def new_dir(self, name: str) -> Path:
        d = self.tmp / name
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        return d

    def close(self):
        for v in self.cache.values():
            if hasattr(v, "close"):
                try:
                    v.close()
                except Exception:
                    pass
        shutil.rmtree(self.tmp, ignore_errors=True)


def run_checks(stage_id: str, title: str, module: str, checks, argv=None, mod=None):
    """Run the checks of one stage and print the report. Returns (exit code, results)."""
    ap = argparse.ArgumentParser(prog=f"python -m capstone_service.build.checks.check_{stage_id.lower()}",
                                 description=f"Acceptance check of {stage_id} {title}.")
    ap.add_argument("--world", default=os.environ.get("CAPSTONE_SERVICE_WORLD", ""),
                    help="the world folder (default capstone_service/world)")
    ap.add_argument("--file", default="", help="check another file (for example a copy of your stage file)")
    ap.add_argument("--package", default="", help=argparse.SUPPRESS)  # maintainers: check another stage package
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--stop-at-first-fail", action="store_true", help="stop after the first failed check")
    a = ap.parse_args(argv)
    say = (lambda *x: None) if a.quiet else (lambda *x: print(*x, flush=True))
    own = f"build/pipeline/{module}/__init__.py" if module == "x2_skill" else f"build/pipeline/{module}.py"
    who = a.file or (f"package {a.package}" if a.package else own)
    say(f"{stage_id} {title}: checks for {who}")
    results = []
    ctx = None
    try:
        ctx = Context(a.world)
        try:
            m = mod or load_stage(module, a.package or None, a.file or None)
        except SyntaxError as e:
            raise Fail(f"{module}.py does not run: SyntaxError on line {e.lineno}: {e.msg}.")
        except ImportError as e:
            raise Fail(f"{module}.py cannot import something: {e}. Check the import lines at the top (and "
                       "pip install -r capstone_service/requirements.txt).")
        except Exception as e:
            raise Fail(f"{module}.py does not load: {type(e).__name__}: {e}")
        for fn in checks:
            label = (fn.__doc__ or fn.__name__).strip().splitlines()[0]
            t = time.time()
            try:
                fn(m, ctx)
                status, msg = "pass", ""
            except NotImplementedError as e:
                what = str(e) or "a function"
                if what.split(" ")[0] not in (stage_id, ""):
                    status, msg = "to do", f"needs {what} first (that stage is not written yet)"
                else:
                    status, msg = "to do", f"not written yet: {what}"
            except Fail as e:
                status, msg = "FAIL", str(e)
            except StageError as e:
                status, msg = "FAIL", f"Your code raised StageError where it should not: {e}"
            except Skip as e:
                status, msg = "skip", str(e)
            except Exception as e:  # a bug in a check must not hide the participant's result
                status, msg = "FAIL", f"The check could not use your result ({type(e).__name__}: {e})."
            results.append((label, status, msg))
            if a.stop_at_first_fail and status == "FAIL":
                say(f"  FAIL   {label}: {msg}")
                break
            say(f"  {status:5s}  {label}  ({time.time() - t:.1f} s)")
            if msg and status != "pass":
                for line in textwrap.wrap(msg, 96):
                    say("         " + line)
    except Fail as e:
        results.append(("load the file", "FAIL", str(e)))
        say(f"  FAIL   {e}")
    except StageError as e:
        results.append(("find the world", "FAIL", str(e)))
        say(f"  FAIL   {e}")
    finally:
        if ctx:
            ctx.close()
    passed = sum(r[1] in ("pass", "skip") for r in results)
    first = next((r for r in results if r[1] not in ("pass", "skip")), None)
    nxt = ""
    if first:
        nxt = (f" Next: {first[2].replace('not written yet: ', 'write ')}." if first[1] == "to do"
               else f" Next: fix the check '{first[0]}'.")
    say(f"{passed} of {len(results)} checks pass." + nxt)
    return (0 if passed == len(results) else 1), results
