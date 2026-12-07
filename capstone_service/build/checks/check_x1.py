"""X1 Observability (optional): acceptance check.  python -m capstone_service.build.checks.check_x1"""
import sys

from ._common import Fail, call, run_checks

MODULE = "x1_observe"


def check_redact(m, ctx):
    """redact: e-mail addresses and phone numbers are masked, the rest stays"""
    got = call(m, "redact", "Call R. Iyer on +91 98450 12345 or mail r.iyer@example.org about E-110.")
    if "[email]" not in got or "[phone]" not in got:
        raise Fail(f"redact gave {got!r}; e-mails become [email], phone numbers (an optional +, then 9 or more digits that "
                   "may be separated by single spaces or dashes) become [phone].")
    if "E-110" not in got or "R. Iyer" not in got:
        raise Fail("redact must keep everything else (alarm codes, names).")
    if call(m, "redact", "part 2906-5502") != "part 2906-5502":
        raise Fail("A part number (4 digits - 4 digits) is not a phone number.")


def check_cost(m, ctx):
    """cost_of: tokens times the price per 1000 tokens"""
    got = call(m, "cost_of", 2000, 500, {"prompt": 0.01, "completion": 0.03})
    if abs(got - 0.035) > 1e-9:
        raise Fail(f"cost_of(2000, 500, prompt 0.01, completion 0.03 per 1000) gave {got}; expected 0.035.")


def check_trace(m, ctx):
    """trace_ticket and summarize_traces: the keys of the contract; p50 and p95"""
    ticket = {"ticket_id": "D-1", "note": "mail me: a@b.org"}
    log = {"status": "done", "seconds": 1.25, "state": {"report": {"action": "remote_advice", "notes": ["x"],
                                                                   "evidence": [{"text": "one two three"}]}}}
    calls = [{"ok": False, "attempt": 0}, {"ok": True, "attempt": 1}, {"ok": True, "attempt": 0}]
    tr = call(m, "trace_ticket", ticket, log, calls)
    keys = {"ticket_id", "status", "seconds", "tool_calls", "tool_errors", "retries", "prompt_tokens",
            "completion_tokens", "cost_usd", "action", "note", "notes"}
    if set(tr) != keys:
        raise Fail(f"A trace has the keys {sorted(keys)}; got {sorted(tr)}.")
    if (tr["tool_calls"], tr["tool_errors"], tr["retries"]) != (3, 1, 1):
        raise Fail("tool_calls counts all calls, tool_errors those with ok False, retries those with attempt > 0.")
    if "a@b.org" in tr["note"]:
        raise Fail("The note in a trace must be redacted.")
    s = call(m, "summarize_traces", [dict(tr, seconds=x) for x in (1, 2, 3, 4, 10)])
    if s.get("p50_seconds") != 3 or s.get("p95_seconds") != 10 or s.get("tickets") != 5:
        raise Fail(f"summarize_traces gave {s}; p50 is the median, p95 the value at position round(0.95 * (n - 1)) "
                   "of the sorted times.")


CHECKS = [check_redact, check_cost, check_trace]


def main(argv=None, mod=None):
    return run_checks("X1", "Observability", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())
