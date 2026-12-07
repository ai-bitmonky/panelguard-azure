"""S8 Final test and report: acceptance check.  python -m capstone_service.build.checks.check_s08

The check never opens the sealed final tickets: it gives your final_test five development tickets instead.
"""
import json
import sys

from capstone_service.given import StageError, load_harness, load_tickets, load_truth

from ._common import Fail, call, run_checks

MODULE = "s08_final"


def _patch(m, ctx):
    tickets = load_tickets("dev", ctx.world)[:5]
    truth = load_truth("dev", ctx.world)
    harness = load_harness("dev", ctx.world)
    old = (m.load_tickets, m.open_sealed)
    m.load_tickets = lambda part="dev", world=None: tickets
    m.open_sealed = lambda world=None: (truth, harness)
    return old


def _unpatch(m, old):
    m.load_tickets, m.open_sealed = old


def check_final(m, ctx):
    """final_test: LOCK first, the run in runs/FINAL, result.json with final = True"""
    runs = ctx.tmp / "runs"
    old = _patch(m, ctx)
    try:
        res = call(m, "final_test", {"name": "baseline"}, ctx.world, runs)
    finally:
        _unpatch(m, old)
    for f in ("LOCK", "result.json", "tickets.csv"):
        if not (runs / "FINAL" / f).is_file():
            raise Fail(f"runs/FINAL/{f} was not written.")
    saved = json.loads((runs / "FINAL" / "result.json").read_text(encoding="utf-8"))
    if saved.get("final") is not True or saved.get("n") != 5 or res.get("n") != 5:
        raise Fail("result.json of the final test holds final = True and n = the number of final tickets.")
    if saved.get("name") != "FINAL":
        raise Fail("The final run is named FINAL (the settings come from the chosen run, the name does not).")


def check_once(m, ctx):
    """the final test runs ONCE: a second call raises StageError; force=True runs again"""
    runs = ctx.tmp / "runs_once"
    old = _patch(m, ctx)
    try:
        call(m, "final_test", {"name": "x"}, ctx.world, runs)
        try:
            m.final_test({"name": "x"}, ctx.world, runs)
        except StageError:
            pass
        except NotImplementedError:
            raise
        except Exception as e:
            raise Fail(f"The second call raised {type(e).__name__}; raise StageError (runs/FINAL/LOCK exists).")
        else:
            raise Fail("The final test ran a second time. Check for runs/FINAL/LOCK first and raise StageError: a test "
                       "set used twice is no longer a fair test.")
        call(m, "final_test", {"name": "x"}, ctx.world, runs, True)
        wos = (runs / "FINAL" / "workorders.jsonl")
        n = sum(1 for _ in open(wos, encoding="utf-8")) if wos.is_file() else 0
        if n > 5:
            raise Fail("With force=True start from an empty work-order store (remove workorders.jsonl, audit.jsonl and "
                       "checkpoints.sqlite of runs/FINAL first), or the old work orders count as duplicates.")
    finally:
        _unpatch(m, old)


def check_page(m, ctx):
    """fill_results_page replaces {{key}} placeholders and returns the keys left unfilled"""
    d = ctx.new_dir("s08_page")
    tpl = d / "template.md"
    tpl.write_text("# Results\nFTF {{final_ftf}}\nNote: {{not_known}}\n", encoding="utf-8")
    left = call(m, "fill_results_page", tpl, {"final_ftf": "80.0%"}, d / "out" / "page.md")
    if not (d / "out" / "page.md").is_file():
        raise Fail("The page was not written to out_md (create its folder if needed).")
    text = (d / "out" / "page.md").read_text(encoding="utf-8")
    if "FTF 80.0%" not in text:
        raise Fail(f"The placeholders were not replaced; the page is {text[:60]!r}")
    if "{{not_known}}" not in text:
        raise Fail("An unknown placeholder must stay in the page (so you see what is missing), not vanish.")
    if list(left or []) != ["not_known"]:
        raise Fail(f"fill_results_page returned {left!r}; return the list of keys left unfilled: ['not_known'].")


CHECKS = [check_final, check_once, check_page]


def main(argv=None, mod=None):
    return run_checks("S8", "Final test and report", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())
