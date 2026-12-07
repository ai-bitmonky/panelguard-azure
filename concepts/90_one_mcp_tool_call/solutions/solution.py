"""One MCP tool call: the host checks the arguments, the server checks the role.

MCP (Model Context Protocol) is a protocol that lets an AI application call tools on a tool server.
This program follows one tool call from the model's proposal to the result. It uses the JSON-RPC 2.0
message shapes of MCP (as in the revision 2025-11-25) for two methods: tools/list and tools/call.
It is a teaching miniature of the protocol: host, model and server run in one Python process,
there is no network and no connection handshake. There is no language model either:
the model's proposals are written in the file.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import json
import re
import textwrap

# Your prediction, before you write code, for situation 3 below: "record", "refused" or "blocked".
#   record  = the server returns the panel record
#   refused = the server refuses the call (an error result)
#   blocked = the host stops the call before it is sent
MY_PREDICTION = ""

# ---- Given: the tool server ----------------------------------------------------------
# The one tool this server lists. inputSchema is a JSON Schema:
# it says which arguments the tool takes.
TOOLS = [
    {
        "name": "get_panel_record",
        "description": "Read the inspection record of one panel.",
        "inputSchema": {
            "type": "object",
            "properties": {"panel_id": {"type": "string", "pattern": "^P[0-9]{3}$"}},
            "required": ["panel_id"],
        },
    }
]
# The records store. Only the server reads it.
RECORDS = {
    "P306": {"panel_id": "P306", "status": "HOLD", "defect": "scratch",
             "scratch_mm": 12, "line": "A"},
}
# Roles that may read panel records.
READER_ROLES = {"operator", "quality_engineer", "auditor"}
# The audit log. The server writes one line here for every tools/call it handles.
AUDIT = []

# ---- Given: three situations ---------------------------------------------------------
# session_role = the role of the signed-in user. The server gets it from the sign-in,
#                never from the tool arguments.
# proposal     = the tool call that the model proposes.
SITUATIONS = [
    {"title": "operator asks about P306", "session_role": "operator",
     "proposal": {"name": "get_panel_record", "arguments": {"panel_id": "P306"}}},
    {"title": "model writes the letter O instead of zero", "session_role": "operator",
     "proposal": {"name": "get_panel_record", "arguments": {"panel_id": "P3O6"}}},
    {"title": "visitor asks; the model adds role=auditor", "session_role": "visitor",
     "proposal": {"name": "get_panel_record",
                  "arguments": {"panel_id": "P306", "role": "auditor"}}},
]


# STEP 1 -------------------------------------------------------------------------------
def make_request(request_id, method, params):
    """Return a JSON-RPC 2.0 request as a dict with the keys jsonrpc, id, method and params."""
    return {
        "jsonrpc": "2.0",  # the protocol version, as text
        "id": request_id,  # the response will carry the same id
        "method": method,  # for example "tools/list" or "tools/call"
        "params": params,  # the details of the request
    }
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def check_arguments(arguments, input_schema):
    """Return a list of problems (short texts). An empty list means the arguments are valid."""
    problems = []
    # Rule 1: every required argument is present.
    for name in input_schema.get("required", []):
        if name not in arguments:
            problems.append(f"missing argument {name}")
    # Rule 2: every argument that has a pattern in the schema matches it completely.
    for name, rules in input_schema.get("properties", {}).items():
        if name in arguments and "pattern" in rules:
            value = arguments[name]
            matches = isinstance(value, str) and re.fullmatch(rules["pattern"], value)
            if not matches:
                problems.append(f"{name} {value!r} does not match {rules['pattern']}")
    return problems
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def tool_result(text, is_error, data=None):
    """Return an MCP tool result: content, isError, and structuredContent when data is given."""
    result = {
        "content": [{"type": "text", "text": text}],  # one text block: what the model reads
        "isError": is_error,  # True when the call did not work
    }
    if data is not None:
        result["structuredContent"] = data  # the same result as data, for programs
    return result
# END STEP 3 ---------------------------------------------------------------------------


# STEP 4 -------------------------------------------------------------------------------
def call_tool(request, session_role):
    """Server side of tools/call: check the role, write one audit line, read the record,
    and return the JSON-RPC response."""
    name = request["params"]["name"]
    panel_id = request["params"]["arguments"]["panel_id"]
    allowed = session_role in READER_ROLES  # the role of the session, not from the arguments
    decision = "allow" if allowed else "deny"
    AUDIT.append(f"role={session_role} tool={name} panel={panel_id} decision={decision}")
    if not allowed:
        result = tool_result(f"Role {session_role} may not read panel records.", True)
    elif panel_id not in RECORDS:
        result = tool_result(f"No record for panel {panel_id}.", True)
    else:
        record = RECORDS[panel_id]  # only the server reads the records store
        result = tool_result(json.dumps(record), False, record)
    return {"jsonrpc": "2.0", "id": request["id"], "result": result}  # same id as the request
# END STEP 4 ---------------------------------------------------------------------------


# ---- Given program: the server's tools/list, the host, and the run -------------------
def list_tools(request):
    """Server side of tools/list: return the listed tools in a JSON-RPC 2.0 response."""
    return {"jsonrpc": "2.0", "id": request["id"], "result": {"tools": TOOLS}}


def server(request, session_role):
    """The server receives one request and chooses the handler by its method."""
    if request["method"] == "tools/list":
        return list_tools(request)
    if request["method"] == "tools/call":
        return call_tool(request, session_role)  # Step 4
    error = {"code": -32601, "message": "Method not found"}
    return {"jsonrpc": "2.0", "id": request["id"], "error": error}


def host_check(proposal, tools):
    """The host checks the model's proposal against the listed tools. Returns a list of problems."""
    listed = {tool["name"]: tool for tool in tools}
    if proposal["name"] not in listed:
        return [f"{proposal['name']} is not a listed tool"]
    return check_arguments(proposal["arguments"], listed[proposal["name"]]["inputSchema"])  # Step 2


def show(label, message):
    """Print one message as JSON text, wrapped to lines of at most 96 characters."""
    text = message if isinstance(message, str) else json.dumps(message)
    print(textwrap.fill(text, 96, initial_indent=f"  {label:<15} ", subsequent_indent=" " * 18))


def main():
    print("One MCP tool call")
    request_id = 1
    print()
    print("Discover the tools (once)")
    request = make_request(request_id, "tools/list", {})  # Step 1
    show("host -> server", request)
    response = server(request, "operator")
    show("server -> host", response)
    tools = response["result"]["tools"]
    summary = []
    for number, situation in enumerate(SITUATIONS, start=1):
        proposal, role = situation["proposal"], situation["session_role"]
        print()
        print(f"Situation {number}: {situation['title']}   (session role: {role})")
        show("model proposes", proposal)
        problems = host_check(proposal, tools)
        if problems:
            show("host check", "STOP: " + "; ".join(problems))
            show("host -> model", "error: the call was not sent: " + "; ".join(problems))
            summary.append((number, "STOP", "not sent", "-", "an error from the host"))
            continue
        show("host check", "OK")
        request_id += 1
        request = make_request(request_id, "tools/call", proposal)  # Step 1
        show("host -> server", request)
        tool_result("", False)  # Step 3 (the server uses it inside Step 4)
        response = server(request, role)  # Step 4
        show("server audit", AUDIT[-1])
        show("server -> host", response)
        result = response["result"]
        text = result["content"][0]["text"]
        show("host -> model", ("error: " if result["isError"] else "") + text)
        decision = AUDIT[-1].split("decision=")[-1]
        if result["isError"]:
            gets = "an error from the server"
        else:
            gets = "the record of " + result["structuredContent"]["panel_id"]
        summary.append((number, "OK", "sent", decision, gets))
    print()
    print("Summary")
    print("  #  host check  tools/call  server  the model gets")
    for number, check, sent, decision, gets in summary:
        print(f"  {number}  {check:<10}  {sent:<10}  {decision:<6}  {gets}")
    print()
    print(f"Audit log: {len(AUDIT)} lines")
    for line in AUDIT:
        print("  " + line)
    print()
    print(f"Your prediction for situation 3: {MY_PREDICTION or '(not written)'}")
    print(f"Result for situation 3: {summary[2][4]}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")
