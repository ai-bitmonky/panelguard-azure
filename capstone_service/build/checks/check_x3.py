"""X3 Agent to agent (optional): acceptance check.  python -m capstone_service.build.checks.check_x3"""
import sys

from ._common import Fail, call, need, run_checks

MODULE = "x3_agents"


class FakeTools:
    def __init__(self):
        self.calls = []

    def call(self, server, tool, args):
        self.calls.append((server, tool, dict(args)))
        if tool == "get_part":
            pn = args["part_number"]
            if pn == "0000-0000":
                return {"ok": False, "data": None, "error": {"code": "not_found", "message": "x", "retryable": False}}
            sup = "1625-5530" if pn == "1625-5510" else None
            return {"ok": True, "data": {"part_number": pn, "status": "superseded" if sup else "current",
                                         "superseded_by": sup, "stock": [{"depot": "WEST", "qty": 2,
                                                                          "lead_days": 3}]}, "error": None}
        return {"ok": True, "data": {"tool": tool}, "error": None}


def check_messages(m, ctx):
    """the three message types validate: serial pattern, quantity 1 or 2, kind fixed"""
    req = need(m, "PartsRequest", "X3")
    need(m, "PartStatus", "X3")
    rep = need(m, "PartsReply", "X3")
    good = req(ticket_id="T", serial="H55V-41230", parts=["1625-5510"], quantity=1)
    if good.model_dump().get("kind") != "parts_request":
        raise Fail("PartsRequest has kind = 'parts_request' (a Literal with that default).")
    for bad in ({"serial": "nope"}, {"quantity": 50}):
        try:
            req(**{"ticket_id": "T", "serial": "H55V-41230", "parts": [], "quantity": 1, **bad})
        except Exception:
            continue
        raise Fail(f"PartsRequest accepted {bad}: a typed message refuses a bad serial and a quantity above 2.")
    r = rep(ticket_id="T", ok=True, parts=[])
    if r.model_dump().get("kind") != "parts_reply":
        raise Fail("PartsReply has kind = 'parts_reply'.")


def check_agent(m, ctx):
    """PartsAgent.handle: one reply per request; supersession only when asked; a bad request is refused politely"""
    tools = FakeTools()
    agent = m.PartsAgent(tools)
    msg = {"kind": "parts_request", "ticket_id": "T", "serial": "H55V-41230", "parts": ["1625-5510", "0000-0000"],
           "quantity": 1, "follow_supersession": True}
    out = call(agent, "handle", msg)
    if not out.get("ok") or [p["part_number"] for p in out.get("parts", [])] != ["1625-5510", "0000-0000"]:
        raise Fail("handle returns a PartsReply dict with one PartStatus per requested part, in order.")
    p0, p1 = out["parts"]
    if p0["status"] != "superseded" or p0["use_instead"] != "1625-5530" or p0["stock_total"] != 2:
        raise Fail(f"First part: {p0}; expected status superseded, use_instead 1625-5530, stock_total 2.")
    if p1["status"] != "unknown":
        raise Fail("A part the parts server does not know has status 'unknown'.")
    out = call(agent, "handle", dict(msg, follow_supersession=False))
    if out["parts"][0]["use_instead"] is not None:
        raise Fail("With follow_supersession False, use_instead stays None.")
    bad = call(agent, "handle", {"ticket_id": "T", "serial": "x"})
    if bad.get("ok") is not False or not bad.get("error"):
        raise Fail("An invalid request gets a PartsReply with ok False and an error text, not an exception.")


def check_router(m, ctx):
    """AgentRouter: parts calls become typed messages; every other call goes straight to the tools"""
    tools = FakeTools()
    tools.calls = []
    r = m.AgentRouter(tools, m.PartsAgent(tools), "T", "H55V-41230")
    res = call(r, "call", "registry", "get_machine", {"serial": "H55V-41230"})
    if res.get("data", {}).get("tool") != "get_machine" or r.messages:
        raise Fail("A call to another server goes straight to the tools, without messages.")
    res = call(r, "call", "parts", "get_part", {"part_number": "1625-5510"})
    if len(r.messages) != 2 or r.messages[0].get("kind") != "parts_request" or \
            r.messages[1].get("kind") != "parts_reply":
        raise Fail("A parts call adds two messages to self.messages: the request and the reply (dicts).")
    d = res.get("data") or {}
    if not res.get("ok") or d.get("status") != "superseded" or d.get("superseded_by") != "1625-5530":
        raise Fail("The router turns the reply back into the parts tool result: status and superseded_by, so the "
                   "workflow does not notice the difference.")
    res = call(r, "call", "parts", "get_part", {"part_number": "0000-0000"})
    if res.get("ok") is not False or (res.get("error") or {}).get("code") != "not_found":
        raise Fail("An unknown part comes back as err('not_found').")


CHECKS = [check_messages, check_agent, check_router]


def main(argv=None, mod=None):
    return run_checks("X3", "Agent to agent", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())
