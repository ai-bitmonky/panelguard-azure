"""Which stages of YOUR pipeline pass their checks, and what to do next.

python -m capstone_service.build.status                       (all stages, about two minutes)
python -m capstone_service.build.status --explain             (what fails, and where to read)
python -m capstone_service.build.status --explain --stage S3  (one stage)
"""
import argparse
import contextlib
import importlib
import io
import sys
import textwrap

from ._stages import STAGES


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.status", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--explain", action="store_true",
                    help="for every stage that does not pass: which contract item fails, why, and where to read")
    ap.add_argument("--stage", default="", help="only this stage, e.g. S3 or X1")
    ap.add_argument("--world", default="", help="the world folder (default capstone_service/world)")
    a = ap.parse_args(argv)
    ids = [s[0] for s in STAGES]
    want = a.stage.strip().upper().replace("S0", "S")
    if want and want not in ids:
        print(f"STOPPED: there is no stage {a.stage}. The stages are: {', '.join(ids)}.")
        return 2
    from .checks._common import run_checks

    explained, first_open = [], None
    print("Your pipeline (capstone_service/build/pipeline/):")
    print(f"  {'stage':5s} {'title':32s} {'result':7s} {'checks':7s} required")
    for sid, fname, check, title, req, folder, section in STAGES:
        if want and sid != want:
            continue
        mod = importlib.import_module(f"capstone_service.build.checks.{check}")
        args = ["--quiet"] + (["--world", a.world] if a.world else [])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code, results = run_checks(sid, title, mod.MODULE, mod.CHECKS, args)
        n_ok = sum(r[1] in ("pass", "skip") for r in results)
        result = "PASS" if code == 0 else ("FAIL" if any(r[1] == "FAIL" for r in results) else "to do")
        print(f"  {sid:5s} {title:32s} {result:7s} {n_ok}/{len(results):<5d} {req}")
        if code != 0:
            explained.append((sid, folder, title, section, results))
            if first_open is None and (req == "required" or want):
                first_open = (sid, check, result)
    print()
    if a.explain:
        for sid, folder, title, section, results in explained:
            print(f"{sid} {title} - read capstone_service/build/stages/{folder}/README.md (roadmap section {section})")
            for label, st, msg in results:
                if st in ("pass", "skip"):
                    continue
                print(f"  [{st}] contract item: {label}")
                for line in textwrap.wrap(msg or "", 92):
                    print("        " + line)
            print("  Where to look: 'Contract' for the exact names and types, 'Spec' for the rules, 'Walkthrough' for "
                  "the steps, 'Likely errors' for this message, then the hints.")
            print()
    elif explained:
        print("Add --explain to see, for every stage that does not pass, which contract item fails and where to read.")
    if first_open:
        sid, check, result = first_open
        print(f"Next: {'fix' if result == 'FAIL' else 'build'} {sid}. Read its page in capstone_service/build/stages/, "
              f"then run: python -m capstone_service.build.checks.{check}")
    elif not want:
        print("All required stages pass. Run your baseline, then cross-check it with a second laptop (the roadmap, section 7.1):")
        print("  python -m capstone_service.build.pipeline.s07_evaluate --name baseline")
        print("  python -m capstone_service.build.crosscheck runs/baseline <the other laptop's result.json>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
