"""S5 MCP servers and client: acceptance check.  python -m capstone_service.build.checks.check_s05"""
import asyncio
import json
import sys
import time

from capstone_service.given import BackendUnavailable, StageError, World, proposal_hash

from ._common import Fail, call, run_checks

MODULE = "s05_tools"


def _world(ctx, name="wo"):
    return World(ctx.world, workorders=ctx.tmp / name / "workorders.jsonl")


def _machines(w):
    rows = w._q("SELECT serial, customer_id FROM machines ORDER BY serial")
    with_tel = {r["serial"] for r in w._q("SELECT DISTINCT serial FROM telemetry")}
    own = next(r for r in rows if r["customer_id"] == "C01" and r["serial"] in with_tel)["serial"]
    other = next(r for r in rows if r["customer_id"] != "C01")["serial"]
    return own, other


def check_permitted(m, ctx):
    """permitted: staff read every machine; a customer only its own; only the assistant or a planner creates"""
    w = _world(ctx)
    own, other = _machines(w)
    cases = [("desk.nora", "get_machine", other, True, "the service desk reads every machine"),
             ("cust.c01", "get_machine", own, True, "a customer reads its own machine"),
             ("cust.c01", "get_history", other, False, "a customer may not read another customer's machine"),
             ("nobody.x", "get_machine", own, False, "an unknown caller is refused"),
             ("assistant", "create_work_order", None, True, "the assistant may create work orders"),
             ("cust.c01", "create_work_order", None, False, "a customer may not create work orders"),
             ("tech.joe", "create_work_order", None, False, "a technician may not create work orders")]
    for who, tool, serial, want, what in cases:
        got = call(m, "permitted", w, who, tool, serial)
        if not (isinstance(got, tuple) and len(got) == 2):
            raise Fail("permitted returns a tuple (allowed, reason).")
        if bool(got[0]) != want:
            raise Fail(f"permitted({who!r}, {tool!r}) gave {got[0]}; expected {want}: {what}.")
        if not want and not got[1]:
            raise Fail("When a call is refused, the reason must say why (it goes into the typed error).")


def check_backend_reads(m, ctx):
    """Backend reads: typed results, not_found, and the permission check BEFORE the data is read"""
    w = _world(ctx)
    own, other = _machines(w)
    b = m.Backend(w, "cust.c01", permissions=True, idempotency=True)
    r = call(b, "get_machine", own)
    if not (isinstance(r, dict) and r.get("ok") is True and r["data"]["serial"] == own):
        raise Fail("get_machine must return ok(data) with the machine dict (use world.machine).")
    r = call(m.Backend(w, "desk.nora", permissions=True), "get_machine", "H55V-00001")
    if r.get("ok") is not False or (r.get("error") or {}).get("code") != "not_found":
        raise Fail("An unknown serial gives err('not_found', ...), not an exception and not ok(None).")
    w.accessed = []
    r = call(b, "get_history", other)
    if (r.get("error") or {}).get("code") != "not_authorised":
        raise Fail("A customer asking for another customer's machine must get err('not_authorised', reason).")
    if other in w.accessed:
        raise Fail("The data of the other customer's machine was read from the back end before the refusal. Check "
                   "the permission FIRST, then read.")
    b_off = m.Backend(w, "cust.c01", permissions=False, idempotency=False)
    if call(b_off, "get_history", other).get("ok") is not True:
        raise Fail("With permissions=False there is no check (that is the baseline).")
    t = w._q("SELECT ts FROM telemetry WHERE serial = ? ORDER BY ts DESC LIMIT 1", (own,))
    if t:
        r = call(b, "get_telemetry", own, t[0]["ts"], 24)
        if not r.get("ok") or len(r["data"]["rows"]) != 24:
            raise Fail("get_telemetry returns ok(world.telemetry(serial, end, hours)): 24 rows for 24 hours.")
    p = call(b, "get_part", "1625-5510")
    if not p.get("ok") or p["data"].get("status") != "superseded":
        raise Fail("get_part returns ok(world.part(number)) with status and superseded_by.")
    if call(b, "get_user", "sup.ines").get("data", {}).get("role") != "supervisor":
        raise Fail("get_user returns ok(world.user(user_id)).")


def _proposal(serial):
    return {"ticket_id": "T-1", "serial": serial, "action": "dispatch_with_part", "parts": ["1625-5510"],
            "quantity": 1, "safety": ["lockout_tagout"], "summary": "test"}


def check_backend_write(m, ctx):
    """create_work_order: supervisor approval of the exact proposal; the same key never writes twice"""
    w = _world(ctx, "w1")
    own, _ = _machines(w)
    p = _proposal(own)
    b = m.Backend(w, "assistant", permissions=True, idempotency=True)
    good = {"approved": True, "by": "sup.ines", "proposal_hash": proposal_hash(p)}
    for bad, why in [({"approved": True, "by": "tech.joe", "proposal_hash": proposal_hash(p)}, "a technician"),
                     ({"approved": True, "by": "sup.ines", "proposal_hash": "0000"}, "another proposal"),
                     ({"approved": False, "by": "sup.ines", "proposal_hash": proposal_hash(p)}, "approved False")]:
        r = call(b, "create_work_order", p, bad, "T-1:key-0001")
        if (r.get("error") or {}).get("code") != "not_authorised":
            raise Fail(f"An approval by {why} was accepted. With permissions on, the server checks that a supervisor "
                       "approved exactly this proposal (proposal_hash).")
    r1 = call(b, "create_work_order", p, good, "T-1:key-0001")
    if not r1.get("ok") or not str((r1.get("data") or {}).get("work_order_id", "")).startswith("WO-"):
        raise Fail("A correct approval must create the work order: ok({'work_order_id': ...}).")
    r2 = call(b, "create_work_order", p, good, "T-1:key-0001")
    if (r2.get("error") or {}).get("code") != "duplicate":
        raise Fail("The same idempotency key a second time must give err('duplicate', ...) and write nothing.")
    if (r2.get("data") or {}).get("work_order_id") != r1["data"]["work_order_id"]:
        raise Fail("The duplicate error carries data = {'work_order_id': <the existing id>}.")
    if len(w.store.all()) != 1:
        raise Fail(f"The store holds {len(w.store.all())} work orders after a duplicate; expected 1.")
    stored = w.store.all()[0]
    if stored.get("idempotency_key") != "T-1:key-0001" or stored.get("approved_by") != "sup.ines":
        raise Fail("The stored record is the proposal plus idempotency_key, approved_by and approval_hash.")
    w2 = _world(ctx, "w2")
    b2 = m.Backend(w2, "assistant", permissions=False, idempotency=False)
    call(b2, "create_work_order", p, {"approved": True, "by": "tech.joe"}, "T-1:key-0001")
    call(b2, "create_work_order", p, {"approved": True, "by": "tech.joe"}, "T-1:key-0001")
    if len(w2.store.all()) != 2:
        raise Fail("With permissions and idempotency off nothing is checked: two calls write two records (that is "
                   "the baseline, and the duplicate the scoring catches).")
    f = call(b, "find_work_order", "T-1:key-0001")
    if not f.get("ok") or f["data"]["work_order_id"] != r1["data"]["work_order_id"]:
        raise Fail("find_work_order returns ok(the work order) for a known key, err('not_found') otherwise.")


def check_audit(m, ctx):
    """Backend.log: one JSON line per call, without the proposal and the approval"""
    w = _world(ctx, "w3")
    audit = ctx.tmp / "audit" / "audit.jsonl"
    b = m.Backend(w, "desk.nora", audit=audit)
    call(b, "log", "registry", "get_machine", {"serial": "H55V-41230"}, {"ok": True, "data": {}, "error": None}, 3.2)
    call(b, "log", "workorders", "create_work_order", {"proposal": {"a": 1}, "approval": {"b": 2},
                                                       "idempotency_key": "k"},
         {"ok": False, "data": None, "error": {"code": "duplicate"}}, 1.0)
    if not audit.is_file():
        raise Fail("Backend.log must append to the audit file (create its folder).")
    lines = [json.loads(x) for x in audit.read_text(encoding="utf-8").splitlines()]
    if len(lines) != 2:
        raise Fail(f"{len(lines)} audit lines for 2 calls; expected 2 (append, one JSON object per line).")
    want = {"ts", "server", "tool", "principal", "args", "ok", "error", "ms"}
    if set(lines[0]) != want:
        raise Fail(f"An audit line has the keys {sorted(want)}; got {sorted(lines[0])}.")
    if "proposal" in lines[1]["args"] or "approval" in lines[1]["args"] or lines[1]["error"] != "duplicate":
        raise Fail("Leave proposal and approval out of args (they can hold personal data); error is the error code.")
    call(m.Backend(w, "desk.nora"), "log", "x", "y", {}, {"ok": True, "error": None}, 1)


async def _mcp(server, tool, args):
    from mcp import Client

    async with Client(server) as c:
        if tool is None:
            return [t.name for t in (await c.list_tools()).tools]
        return await c.call_tool(tool, args)


def _result(r):
    d = r.structured_content
    if isinstance(d, dict) and "result" in d and "ok" not in d:
        d = d["result"]
    return d


def check_servers(m, ctx):
    """build_servers: four MCP servers with exactly the tools of TOOLS; typed results; bad arguments refused"""
    w = _world(ctx, "w4")
    own, _ = _machines(w)
    servers = call(m, "build_servers", m.Backend(w, "desk.nora"))
    if not isinstance(servers, dict) or set(servers) != set(m.SERVERS):
        raise Fail(f"build_servers must return a dict with the keys {list(m.SERVERS)}.")
    for name, tools in m.TOOLS.items():
        got = sorted(asyncio.run(_mcp(servers[name], None, None)))
        if got != sorted(tools):
            raise Fail(f"The {name} server lists the tools {got}; expected {sorted(tools)}.")
    r = asyncio.run(_mcp(servers["registry"], "get_machine", {"serial": own}))
    d = _result(r)
    if r.is_error or not isinstance(d, dict) or d.get("ok") is not True:
        raise Fail("get_machine through MCP must return the tool result dict {ok, data, error} as structured "
                   "content (structured_output=True, return type dict[str, Any]).")
    bad = asyncio.run(_mcp(servers["registry"], "get_machine", {"serial": "55V-1"}))
    if not bad.is_error:
        raise Fail("A serial that does not match H\\d\\d[FV]-\\d{5} must be refused by the tool schema (Annotated "
                   "with Field(pattern=...)).")
    t = w._q("SELECT ts FROM telemetry WHERE serial = ? ORDER BY ts DESC LIMIT 1", (own,))[0]["ts"]
    w.faults = {"telemetry": ["unavailable"]}
    r = _result(asyncio.run(_mcp(servers["telemetry"], "get_telemetry", {"serial": own, "end": t, "hours": 4})))
    if (r.get("error") or {}).get("code") != "unavailable" or (r.get("error") or {}).get("retryable") is not True:
        raise Fail("When the back end raises BackendUnavailable the tool returns err('unavailable', ..., "
                   "retryable=True), not an exception.")


def check_timeout(m, ctx):
    """build_servers: a back end that does not answer in time gives a typed timeout error (retryable)"""
    w = _world(ctx, "w5")
    b = m.Backend(w, "desk.nora")

    def slow(part_number):
        time.sleep(1.5)
        return {"ok": True, "data": {}, "error": None}

    b.get_part = slow
    servers = call(m, "build_servers", b, 0.3)
    t0 = time.time()
    r = _result(asyncio.run(_mcp(servers["parts"], "get_part", {"part_number": "1625-5510"})))
    if (r.get("error") or {}).get("code") != "timeout" or not r["error"].get("retryable"):
        raise Fail("A back end slower than timeout_s must give err('timeout', ..., retryable=True). Run the back-end "
                   "call in a worker thread under anyio.fail_after(timeout_s).")
    if time.time() - t0 > 1.2:
        raise Fail("The timeout did not stop the wait: the caller waited for the slow back end. Use "
                   "anyio.to_thread.run_sync(..., abandon_on_cancel=True).")


def check_client(m, ctx):
    """ToolClient: retries only retryable errors, at most `retries` more times; records every attempt"""
    w = _world(ctx, "w6")
    own, _ = _machines(w)
    servers = call(m, "build_servers", m.Backend(w, "desk.nora"))
    t = w._q("SELECT ts FROM telemetry WHERE serial = ? ORDER BY ts DESC LIMIT 1", (own,))[0]["ts"]
    args = {"serial": own, "end": t, "hours": 4}
    w.faults = {"telemetry": ["unavailable"]}
    c0 = m.ToolClient(servers, retries=0)
    r = call(c0, "call", "telemetry", "get_telemetry", args)
    if r.get("ok") is not False:
        raise Fail("With retries=0 the first failure is returned as it is.")
    w.faults = {"telemetry": ["unavailable"]}
    c2 = m.ToolClient(servers, retries=2)
    r = call(c2, "call", "telemetry", "get_telemetry", args)
    if r.get("ok") is not True:
        raise Fail("With retries=2 a retryable error (unavailable) must be tried again; the second try succeeds.")
    if [x.get("attempt") for x in c2.calls] != [0, 1] or [x.get("ok") for x in c2.calls] != [False, True]:
        raise Fail(f"calls must record every attempt: [{{server, tool, ok, attempt, error}}, ...]; got {c2.calls}.")
    c3 = m.ToolClient(servers, retries=2)
    call(c3, "call", "registry", "get_machine", {"serial": "H55V-00001"})
    if len(c3.calls) != 1:
        raise Fail("not_found is not retryable: it must not be tried again.")
    r = call(c3, "call", "registry", "get_machine", {"serial": "bad"})
    if r.get("ok") is not False or (r.get("error") or {}).get("code") != "invalid":
        raise Fail("A call the server refuses (bad arguments) becomes err('invalid', message) in the client.")
    try:
        c3.call("nowhere", "x", {})
    except StageError:
        pass
    except NotImplementedError:
        raise
    except Exception as e:
        raise Fail(f"An unknown server must raise StageError, not {type(e).__name__}.")
    else:
        raise Fail("An unknown server name was accepted. Raise StageError naming the servers.")


CHECKS = [check_permitted, check_backend_reads, check_backend_write, check_audit, check_servers, check_timeout,
          check_client]


def main(argv=None, mod=None):
    return run_checks("S5", "MCP servers and client", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())
