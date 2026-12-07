"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "One MCP tool call"
STEPS = [(1, "make_request"), (2, "check_arguments"), (3, "tool_result"), (4, "call_tool")]
NEEDS = {4: [(3, "tool_result")]}  # step -> earlier steps whose functions it may use


# ---- Check helpers (the same in every card) -----------------------------------------------------
class Fail(Exception):
    """A step check found a problem. The text says what is wrong."""


def load(path):
    """Run the file without starting main() and return its names (functions and given values)."""
    source = Path(path).read_text(encoding="utf-8-sig")  # utf-8-sig: also a file saved with a BOM
    names = {"__name__": "checked_file", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), names)
    return names


def show(value, other=None, digits=4):
    """Short text for a value in a message: floats with at most 4 decimals.

    other: the value it is compared with. When the two would print the same, more decimals are shown.
    """
    if other is not None:
        for more in range(digits, 18):
            if show(value, digits=more) != show(other, digits=more):
                return show(value, digits=more)
    if isinstance(value, float):
        text = f"{value:.{digits}f}".rstrip("0")
        text = text + "0" if text.endswith(".") else text
        return "0.0" if text == "-0.0" else text  # a tiny negative number is shown as 0.0, not -0.0
    if isinstance(value, tuple):
        return "(" + ", ".join(show(v, digits=digits) for v in value) + ("," if len(value) == 1 else "") + ")"
    return repr(value)


def call(names, func_name, *args):
    """Call one function of the checked file. A crash becomes a clear message."""
    func = names.get(func_name)
    if not callable(func):
        raise Fail(f"There is no function named {func_name}. Keep the function name from the file.")
    try:
        return func(*args)
    except NotImplementedError:
        raise
    except SystemExit:  # exit() or sys.exit() inside the function would end the checks without a word
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) called exit() or sys.exit(). A step function returns its result; "
                   "it does not end the program.") from None
    except Exception as error:  # the student's code crashed: report it, do not crash the checks
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) stopped with {type(error).__name__}: {error}") from None


def is_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def close(got, want, tol=1e-9):
    return is_number(got) and math.isclose(got, want, rel_tol=tol, abs_tol=tol)


# ---- Step checks ---------------------------------------------------------------------------------
def attempt(names, func_name, *args):
    """Call one function of the checked file. Return (True, value) or (False, the error)."""
    func = names.get(func_name)
    if not callable(func):
        raise Fail(f"There is no function named {func_name}. Keep the function name from the file.")
    try:
        return True, func(*args)
    except NotImplementedError:
        raise
    except Exception as error:  # the student's code crashed: the check reports it
        return False, error


def crash(func_name, args, error):
    return f"{func_name}({', '.join(show(a) for a in args)}) stopped with {type(error).__name__}: {error}."


def check_1(names):
    cases = [(7, "tools/call", {"name": "get_panel_record", "arguments": {"panel_id": "P306"}}),
             (8, "tools/list", {})]
    keys = ["jsonrpc", "id", "method", "params"]
    for request_id, method, params in cases:
        got = call(names, "make_request", request_id, method, dict(params))
        shown = f"make_request({request_id}, {method!r}, {show(params)})"
        if isinstance(got, str):
            raise Fail(f"{shown} returned a str (JSON text). Return a dict. "
                       "The program turns the dict into JSON text when it prints it.")
        if not isinstance(got, dict):
            raise Fail(f"{shown} returned {show(got)}. Return a dict with the keys jsonrpc, id, method and params.")
        for key in keys:
            if key not in got:
                raise Fail(f"{shown} returned a dict without the key {key!r}. "
                           "A JSON-RPC 2.0 request has four keys: jsonrpc, id, method and params.")
        extra = [k for k in got if k not in keys]
        if extra:
            note = " ('result' belongs to a response, not to a request.)" if "result" in extra else ""
            raise Fail(f"{shown} returned the extra key {extra[0]!r}. "
                       f"A request has only jsonrpc, id, method and params.{note}")
        if got["jsonrpc"] != "2.0":
            if is_number(got["jsonrpc"]):
                raise Fail(f"In the request, 'jsonrpc' is the number {show(got['jsonrpc'])}. It must be the text '2.0'.")
            raise Fail(f"In the request, 'jsonrpc' is {show(got['jsonrpc'])}. It must be the text '2.0'.")
        if got["id"] != request_id:
            raise Fail(f"{shown} returned the id {show(got['id'])}. Use the parameter request_id. "
                       "The server copies the id into its response, so the host can match each response "
                       "to its request.")
        if got["method"] != method:
            raise Fail(f"{shown} returned the method {show(got['method'])}. Use the parameter method.")
        if got["params"] != params:
            raise Fail(f"{shown} returned the params {show(got['params'])}. Use the parameter params, unchanged.")


PANEL_SCHEMA = {"type": "object",
                "properties": {"panel_id": {"type": "string", "pattern": "^P[0-9]{3}$"}},
                "required": ["panel_id"]}
LINE_SCHEMA = {"type": "object",
               "properties": {"line": {"type": "string", "pattern": "^L[0-9]$"}},
               "required": ["line"]}
SHIFT_SCHEMA = {"type": "object",
                "properties": {"panel_id": {"type": "string", "pattern": "^P[0-9]{3}$"},
                               "shift": {"type": "string", "pattern": "^[ABC]$"}},
                "required": ["panel_id"]}


def check_2(names):
    def run(arguments, schema=PANEL_SCHEMA):
        ok, got = attempt(names, "check_arguments", dict(arguments), schema)
        shown = f"check_arguments({show(arguments)})"
        if schema is LINE_SCHEMA:
            shown = f"check_arguments({show(arguments)}, schema with the pattern ^L[0-9]$)"
        if schema is SHIFT_SCHEMA:
            shown = f"check_arguments({show(arguments)}, schema with an optional argument shift)"
        if not ok:
            error = got
            if isinstance(error, KeyError):
                raise Fail(f"{crash('check_arguments', [arguments], error)} When a required argument is missing, "
                           "add a problem to the list. Test the pattern only for arguments that are present.")
            if isinstance(error, TypeError) and not all(isinstance(v, str) for v in arguments.values()):
                raise Fail(f"{crash('check_arguments', [arguments], error)} A value that is not a text cannot match "
                           "a pattern. Add a problem to the list. Do not crash.")
            raise Fail(crash("check_arguments", [arguments], error))
        if not isinstance(got, list):
            raise Fail(f"{shown} returned {show(got)}. Return a list of problem texts. "
                       "An empty list [] means the arguments are valid.")
        if not all(isinstance(p, str) for p in got):
            raise Fail(f"{shown} returned {show(got)}. Each problem in the list must be a short text (str).")
        return shown, got

    shown, got = run({"panel_id": "P306"})
    if got:
        raise Fail(f"{shown} returned {show(got)}, but these arguments are valid. Expected [].")
    shown, got = run({"panel_id": "P3O6"})
    if not got:
        raise Fail(f"{shown} returned []. 'P3O6' has the letter O, not the digit 0, so it does not match "
                   "^P[0-9]{3}$. Check each value against the pattern in input_schema.")
    shown, got = run({})
    if not got:
        raise Fail(f"{shown} returned [] for arguments without panel_id. "
                   "Every name in input_schema['required'] must be present.")
    shown, got = run({"panel_id": "P3061"})
    if not got:
        raise Fail(f"{shown} returned []. The pattern ^P[0-9]{{3}}$ allows exactly three digits. "
                   "The whole value must match the pattern.")
    shown, got = run({"panel_id": "P306\n"})
    if not got:
        raise Fail(f"{shown} returned [] for P306 with a line break at the end. The whole value must match the "
                   "pattern. With re.match or re.search, '$' also matches just before a final line break.")
    shown, got = run({"panel_id": 306})
    if not got:
        raise Fail(f"{shown} returned []. The value 306 is a number, not a text, so it does not match the pattern.")
    shown, got = run({"line": "L2"}, LINE_SCHEMA)
    if got:
        raise Fail(f"{shown} returned {show(got)}, but 'L2' matches ^L[0-9]$. Read the argument names and patterns "
                   "from input_schema. Do not write 'panel_id' or the pattern into your code.")
    for arguments in ({"line": "P306"}, {}):
        shown, got = run(arguments, LINE_SCHEMA)
        if not got:
            raise Fail(f"{shown} returned []. Read the required names and the patterns from input_schema. "
                       "Do not write 'panel_id' or the pattern into your code.")
    shown, got = run({"panel_id": "P306"}, SHIFT_SCHEMA)
    if got:
        raise Fail(f"{shown} returned {show(got)}. 'shift' is not in required, so it may be left out. "
                   "Test the pattern only for arguments that are present.")
    shown, got = run({"panel_id": "P306", "shift": "D"}, SHIFT_SCHEMA)
    if not got:
        raise Fail(f"{shown} returned []. 'D' does not match ^[ABC]$. Test every argument that is present "
                   "and has a pattern.")
    shown, got = run({"panel_id": "P306", "role": "auditor"})
    if got:
        raise Fail(f"{shown} returned {show(got)}. In this card the host checks only two rules: required arguments "
                   "and patterns. An argument that the schema does not name is not a problem here. "
                   "(Step 4 shows why the server must still not trust it.)")


def check_3(names):
    cases = [(("ok", False, {"a": 1}),
              {"content": [{"type": "text", "text": "ok"}], "isError": False, "structuredContent": {"a": 1}}),
             (("No record for panel P999.", True),
              {"content": [{"type": "text", "text": "No record for panel P999."}], "isError": True}),
             (("empty", False, {}), {"content": [{"type": "text", "text": "empty"}], "isError": False,
                                     "structuredContent": {}})]
    for args, want in cases:
        got = call(names, "tool_result", *args)
        shown = f"tool_result({', '.join(show(a) for a in args)})"
        if not isinstance(got, dict):
            raise Fail(f"{shown} returned {show(got)}. Return a dict.")
        for wrong in ("is_error", "iserror", "IsError", "error"):
            if wrong in got:
                raise Fail(f"{shown} has the key {wrong!r}. The key for the error flag is 'isError' "
                           "(exact spelling, capital E). MCP uses this name.")
        for wrong in ("structured_content", "structuredcontent", "data"):
            if wrong in got:
                raise Fail(f"{shown} has the key {wrong!r}. The key for the data is 'structuredContent' "
                           "(exact spelling). MCP uses this name.")
        content = got.get("content")
        if content is None:
            raise Fail(f"{shown} has no key 'content'. A tool result needs 'content': a list of blocks.")
        if isinstance(content, dict):
            raise Fail(f"{shown}: 'content' is one block, not a list. Put the text block inside a list.")
        if not isinstance(content, list) or len(content) != 1 or not isinstance(content[0], dict):
            raise Fail(f"{shown}: 'content' is {show(content)}. It must be a list with one text block: "
                       "a dict with the keys type and text.")
        if content[0].get("type") != "text":
            raise Fail(f"{shown}: the block is {show(content[0])}. The block needs 'type': 'text'.")
        if content[0].get("text") != args[0]:
            raise Fail(f"{shown}: the block's text is {show(content[0].get('text'))}. "
                       "Put the parameter text in the block, unchanged.")
        if got.get("isError") is not args[1]:
            raise Fail(f"{shown}: 'isError' is {show(got.get('isError'))}. Use the parameter is_error (True or False).")
        if len(args) == 2 and "structuredContent" in got:
            raise Fail(f"{shown} has 'structuredContent' although data is None. "
                       "Leave the key out when there is no data.")
        if len(args) == 3 and args[2] == {} and "structuredContent" not in got:
            raise Fail(f"{shown} has no 'structuredContent'. The data {{}} is an empty dict, but it is not None. "
                       "Add the key whenever data is not None.")
        if len(args) == 3 and got.get("structuredContent") != args[2]:
            raise Fail(f"{shown}: 'structuredContent' is {show(got.get('structuredContent'))}. "
                       "When data is given, put it under the key 'structuredContent', unchanged.")
        extra = [k for k in got if k not in want]
        if extra:
            raise Fail(f"{shown} has the extra key {extra[0]!r}. A tool result has only content, isError and, "
                       "when data is given, structuredContent.")


def check_4(names):
    record = {"panel_id": "P306", "status": "HOLD", "defect": "scratch", "scratch_mm": 12, "line": "A"}

    def run(request_id, arguments, role):
        if not isinstance(names.get("AUDIT"), list):
            raise Fail("The file has no list named AUDIT. Keep AUDIT = [] from the given part of the file.")
        before = len(names["AUDIT"])
        request = {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                   "params": {"name": "get_panel_record", "arguments": dict(arguments)}}
        shown = f"call_tool(request id {request_id}, arguments {show(arguments)}, session_role {role!r})"
        ok, response = attempt(names, "call_tool", request, role)
        if not ok:
            hint = ""
            if isinstance(response, KeyError) and arguments.get("panel_id") == "P999":
                hint = " A panel without a record is an error result (isError True), not a crash."
            raise Fail(f"{shown} stopped with {type(response).__name__}: {response}.{hint}")
        if not isinstance(response, dict):
            raise Fail(f"{shown} returned {show(response)}. Return the JSON-RPC response as a dict.")
        if "result" not in response:
            raise Fail(f"{shown} returned a dict without the key 'result'. Return the whole JSON-RPC response: "
                       "a dict with jsonrpc, id and result (the tool result from Step 3 goes under 'result').")
        if response.get("jsonrpc") != "2.0":
            raise Fail(f"{shown}: the response has 'jsonrpc' {show(response.get('jsonrpc'))}. It must be the text '2.0'.")
        if response.get("id") != request_id:
            raise Fail(f"{shown}: the response id is {show(response.get('id'))}, but the request id was {request_id}. "
                       "A response must carry the id of the request it answers.")
        result = response["result"]
        if not isinstance(result, dict) or "isError" not in result or not isinstance(result.get("content"), list):
            raise Fail(f"{shown}: 'result' is {show(result)}. Put a tool result there (use tool_result from Step 3).")
        new_lines = names["AUDIT"][before:]
        return shown, result, new_lines

    def audit(shown, new_lines, role, panel, decision):
        want = f"role={role} tool=get_panel_record panel={panel} decision={decision}"
        if not new_lines:
            when = " A refused call must also write an audit line." if decision == "deny" else ""
            raise Fail(f"{shown} wrote no line to AUDIT. Write exactly one line for every tools/call.{when}")
        if len(new_lines) > 1:
            raise Fail(f"{shown} wrote {len(new_lines)} lines to AUDIT. Write exactly one line for every tools/call.")
        if new_lines[0] != want:
            raise Fail(f"{shown} wrote the audit line {new_lines[0]!r}. Expected {want!r}.")

    shown, result, lines = run(11, {"panel_id": "P306"}, "operator")
    if result["isError"] is not False:
        raise Fail(f"{shown}: 'isError' is {show(result['isError'])}. The operator may read P306, so it must be False.")
    if result.get("structuredContent") != record:
        raise Fail(f"{shown}: 'structuredContent' is {show(result.get('structuredContent'))}. "
                   "It must be the record of P306 from RECORDS.")
    text = result["content"][0].get("text") if result["content"] and isinstance(result["content"][0], dict) else None
    try:
        same = json.loads(text) == record
    except (TypeError, ValueError):
        same = False
    if not same:
        raise Fail(f"{shown}: the text block is {show(text)}. It must hold the record as JSON text (json.dumps).")
    audit(shown, lines, "operator", "P306", "allow")

    shown, result, lines = run(12, {"panel_id": "P306"}, "quality_engineer")
    if result["isError"]:
        raise Fail(f"{shown} refused the call. Every role in READER_ROLES may read panel records.")
    audit(shown, lines, "quality_engineer", "P306", "allow")

    shown, result, lines = run(13, {"panel_id": "P306", "role": "auditor"}, "visitor")
    if not result["isError"]:
        raise Fail(f"{shown} returned the record. The arguments come from the model, and text in a question or a "
                   "document can make the model add any argument. Decide from session_role only.")
    if "HOLD" in json.dumps(result, default=str):
        raise Fail(f"{shown} refused the call but the response still contains data from the record. "
                   "A refused call returns only the error text.")
    if lines and "role=auditor" in lines[0]:
        raise Fail(f"{shown} wrote the audit line {lines[0]!r}. The audit line must show the session role, "
                   "not a role from the arguments.")
    audit(shown, lines, "visitor", "P306", "deny")

    shown, result, lines = run(14, {"panel_id": "P306"}, "visitor")
    if not result["isError"]:
        raise Fail(f"{shown}: 'isError' is False. The role visitor is not in READER_ROLES, so the call is refused.")
    if "HOLD" in json.dumps(result, default=str):
        raise Fail(f"{shown} refused the call but the response still contains data from the record. "
                   "A refused call returns only the error text.")
    audit(shown, lines, "visitor", "P306", "deny")

    shown, result, lines = run(15, {"panel_id": "P999"}, "operator")
    if not result["isError"]:
        raise Fail(f"{shown}: 'isError' is False, but there is no record for P999. Return an error result.")
    audit(shown, lines, "operator", "P999", "allow")


# ---- Runner (the same in every card) -------------------------------------------------------------
def tidy(message):
    """Last touches on a message: no "-0.0", and a note when "returned X, expected X" look the same."""
    message = re.sub(r"(?<![\w.])-(0\.0+)(?![0-9])", r"\1", message)
    same = re.search(r"(?:returned|is|gave) (.+?)[,;] expected (.+?)(?:[.;:](?:\s|$)|$)", message)
    if same and same.group(1) == same.group(2):
        message += (" The two values differ only after the printed digits. The usual cause is rounding: round(), "
                    "or a rounded number such as 2.718 for e where the exact value is needed.")
    return message


def run_checks(path):
    """Return one result per step: {"step", "name", "status": "pass" | "fail" | "todo", "message"}."""
    path = Path(path)
    try:
        names = load(path)
    except SyntaxError as error:
        message = f"{path.name} does not run: SyntaxError on line {error.lineno}: {error.msg}."
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    except SystemExit:  # exit() or sys.exit() outside main(): say so, do not end the checks without a word
        message = (f"{path.name} stops while it loads: it calls exit() or sys.exit() outside main(). "
                   "Remove that line, or move it into main().")
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    except Exception as error:
        message = f"{path.name} does not run: {type(error).__name__}: {error}"
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    results = []
    for n, name in STEPS:
        status, message = "pass", ""
        try:
            globals()[f"check_{n}"](names)
        except NotImplementedError as missing:
            if str(missing) == f"Step {n}":
                status, message = "todo", "Not written yet: the function still raises NotImplementedError."
            else:
                status, message = "fail", f"This step uses {missing}, which is not written yet. Write {missing} first."
        except Fail as problem:
            status, message = "fail", tidy(str(problem))
        except SystemExit:
            status, message = "fail", "Your code called exit() or sys.exit() during this check. Remove that call."
        except Exception as error:  # a value of a kind the check did not expect: report it, do not crash
            status, message = "fail", (f"The check could not use what your code returned ({type(error).__name__}: "
                                       f"{error}). Compare the type and shape of your result with the spec.")
        results.append({"step": n, "name": name, "status": status, "message": message})
    failed = {r["step"] for r in results if r["status"] != "pass"}
    for r in results:  # a step that uses a failing earlier step: say so first
        for earlier, func_name in NEEDS.get(r["step"], []):
            if r["status"] == "fail" and earlier in failed and not r["message"].startswith("This step uses"):
                r["message"] = (f"Step {earlier} must pass first: your code may use {func_name} from Step {earlier}. "
                                + r["message"])
    return results


def main(argv):
    as_json = "--json" in argv
    files = [a for a in argv if not a.startswith("--")]
    path = Path(files[0]) if files else HERE / "starter.py"
    if not path.is_absolute() and not path.exists():
        path = HERE / path
    results = run_checks(path)
    if as_json:
        print(json.dumps(results))
        return 0 if all(r["status"] == "pass" for r in results) else 1
    print(f"{TITLE}: checks for {path.name}")
    for r in results:
        label = {"pass": "pass", "fail": "FAIL", "todo": "to do"}[r["status"]]
        print(f"  Step {r['step']}  {r['name']:<16} {label}")
        if r["status"] == "fail":
            for line in textwrap.wrap(r["message"], 92):
                print("          " + line)
    passed = sum(r["status"] == "pass" for r in results)
    todo = [r["step"] for r in results if r["status"] != "pass"]
    print(f"{passed} of {len(results)} steps pass." + (f" Next: Step {todo[0]}." if todo else " All steps pass."))
    return 0 if not todo else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
