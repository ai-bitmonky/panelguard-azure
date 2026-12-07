# One MCP tool call: the host checks the arguments, the server checks the role

MCP (Model Context Protocol) is a protocol that lets an AI application call tools on a tool server. You write four parts of one tool call: the JSON-RPC request, the host's check of the model's proposal, the tool result, and the server's handling of tools/call with its role check and audit line. This card is a teaching miniature of the protocol: it uses the message shapes of tools/list and tools/call as in the MCP revision 2025-11-25 (newer revisions add more fields), in one Python process.

Time: 10 to 12 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Host**: the AI application. It talks to the model and sends tool calls to the server.
- **Model**: the language model. It only proposes a tool call. Here the proposals are written in the file.
- **Server (MCP server)**: the program that owns the tool and the records. It runs the tool.
- **JSON-RPC 2.0**: the message format. A request has jsonrpc, id, method and params. A response has jsonrpc, the same id, and result.
- **Session role**: the role of the signed-in user. The server gets it from the sign-in, never from the tool arguments.

## 1. Predict (before you write code)
Situation 3: a visitor is signed in (session role: visitor). The model proposes get_panel_record for P306 and adds the argument role = auditor. The role auditor may read panel records. The role visitor may not. What happens?

- `"record"`: The server returns the panel record.
- `"refused"`: The server refuses the call (an error result).
- `"blocked"`: The host stops the call before it is sent.

Write your answer into `starter.py`, for example `MY_PREDICTION = "record"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/90_one_mcp_tool_call
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Build a JSON-RPC 2.0 request
Write `make_request(request_id, method, params)`.
- Return a dict with exactly four keys:
- `"jsonrpc"`: the text `"2.0"` (a text, not the number 2.0).
- `"id"`: the parameter `request_id`.
- `"method"`: the parameter `method`, for example `"tools/list"` or `"tools/call"`.
- `"params"`: the parameter `params`, unchanged.
- Return the dict, not JSON text. The program turns the dict into JSON text when it prints it.
- Example: `make_request(1, "tools/list", {})` returns `{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One MCP tool call"). Write only Step 1.

Context: A teaching miniature of one MCP (Model Context Protocol) tool call, in one Python process. The host (the AI application) gets the tool list from the server with tools/list, checks the tool call that the model proposes, and sends it to the server with tools/call. The server checks the role of the signed-in user, writes an audit line, reads the record and returns the result. Messages use the JSON-RPC 2.0 shapes of MCP. Step 1 builds the request message that the host sends to the server.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def make_request(request_id, method, params):
    """Return a JSON-RPC 2.0 request as a dict with the keys jsonrpc, id, method and params."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `make_request(request_id, method, params)`.
- Return a dict with exactly four keys:
- `"jsonrpc"`: the text `"2.0"` (a text, not the number 2.0).
- `"id"`: the parameter `request_id`.
- `"method"`: the parameter `method`, for example `"tools/list"` or `"tools/call"`.
- `"params"`: the parameter `params`, unchanged.
- Return the dict, not JSON text. The program turns the dict into JSON text when it prints it.
- Example: `make_request(1, "tools/list", {})` returns `{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}`.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

The server copies the id into its response. This is how the host knows which response answers which request.
</details>

<details><summary>Hint 2</summary>

The value of jsonrpc is in quotes: "2.0". In JSON, the number 2.0 and the text "2.0" are different values.
</details>

### Step 2. The host checks the arguments against the schema
Write `check_arguments(arguments, input_schema)`. The host calls it before it sends a tools/call. `input_schema` is the inputSchema of the tool from tools/list (see TOOLS at the top of the file).
- Return a list of problems. Each problem is a short text, for example `"missing argument panel_id"`. An empty list means that the arguments are valid.
- Rule 1: every name in `input_schema["required"]` must be a key in `arguments`.
- Rule 2: for every name in `input_schema["properties"]` that has a `"pattern"` and is present in `arguments`: the value must be a text (str) that matches the pattern completely. Use `re.fullmatch`.
- Read the names and the patterns from `input_schema`. Do not write `panel_id` or the pattern into the code: the checks use other schemas too.
- Check only these two rules. An argument that the schema does not name (for example `role`) is not a problem here.
- Expected: `{"panel_id": "P306"}` gives `[]`. `{"panel_id": "P3O6"}` (the letter O) gives one problem. `{}` gives one problem.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One MCP tool call"). Write only Step 2.

Context: A teaching miniature of one MCP (Model Context Protocol) tool call, in one Python process. The host (the AI application) gets the tool list from the server with tools/list, checks the tool call that the model proposes, and sends it to the server with tools/call. The server checks the role of the signed-in user, writes an audit line, reads the record and returns the result. Messages use the JSON-RPC 2.0 shapes of MCP. Step 2 is the host's check of the model's proposal, before the call is sent.

The file already has these lines (outside Step 2):
```python
TOOLS = [{"name": "get_panel_record", "description": "Read the inspection record of one panel.", "inputSchema": {"type": "object", "properties": {"panel_id": {"type": "string", "pattern": "^P[0-9]{3}$"}}, "required": ["panel_id"]}}]
import re
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def check_arguments(arguments, input_schema):
    """Return a list of problems (short texts). An empty list means the arguments are valid."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `check_arguments(arguments, input_schema)`. The host calls it before it sends a tools/call. `input_schema` is the inputSchema of the tool from tools/list (see TOOLS at the top of the file).
- Return a list of problems. Each problem is a short text, for example `"missing argument panel_id"`. An empty list means that the arguments are valid.
- Rule 1: every name in `input_schema["required"]` must be a key in `arguments`.
- Rule 2: for every name in `input_schema["properties"]` that has a `"pattern"` and is present in `arguments`: the value must be a text (str) that matches the pattern completely. Use `re.fullmatch`.
- Read the names and the patterns from `input_schema`. Do not write `panel_id` or the pattern into the code: the checks use other schemas too.
- Check only these two rules. An argument that the schema does not name (for example `role`) is not a problem here.
- Expected: `{"panel_id": "P306"}` gives `[]`. `{"panel_id": "P3O6"}` (the letter O) gives one problem. `{}` gives one problem.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

Use two loops: one over `input_schema["required"]`, one over `input_schema["properties"]`.
</details>

<details><summary>Hint 2</summary>

`re.fullmatch(pattern, value)` returns None when the whole value does not match. Test first that the value is a str: with a number, re.fullmatch stops with TypeError.
</details>

### Step 3. Build the tool result
Write `tool_result(text, is_error, data=None)`. The server uses it to build the result of a tools/call.
- Return a dict with these keys:
- `"content"`: a list with one text block. A text block is the dict `{"type": "text", "text": text}`.
- `"isError"`: the parameter `is_error` (True or False).
- `"structuredContent"`: the parameter `data`. Add this key only when `data` is not None.
- The key names are exact: `isError` and `structuredContent`. MCP uses these names.
- Example: `tool_result("No record for panel P999.", True)` has only the keys content and isError.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One MCP tool call"). Write only Step 3.

Context: A teaching miniature of one MCP (Model Context Protocol) tool call, in one Python process. The host (the AI application) gets the tool list from the server with tools/list, checks the tool call that the model proposes, and sends it to the server with tools/call. The server checks the role of the signed-in user, writes an audit line, reads the record and returns the result. Messages use the JSON-RPC 2.0 shapes of MCP. Step 3 builds the MCP tool result that the server puts into its response to tools/call.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def tool_result(text, is_error, data=None):
    """Return an MCP tool result: content, isError, and structuredContent when data is given."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `tool_result(text, is_error, data=None)`. The server uses it to build the result of a tools/call.
- Return a dict with these keys:
- `"content"`: a list with one text block. A text block is the dict `{"type": "text", "text": text}`.
- `"isError"`: the parameter `is_error` (True or False).
- `"structuredContent"`: the parameter `data`. Add this key only when `data` is not None.
- The key names are exact: `isError` and `structuredContent`. MCP uses these names.
- Example: `tool_result("No record for panel P999.", True)` has only the keys content and isError.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

content is a list because a tool result can have several blocks. Here it has one.
</details>

<details><summary>Hint 2</summary>

Build the dict with content and isError first. Then add structuredContent with an `if`.
</details>

### Step 4. The server handles tools/call: role, audit line, record
Write `call_tool(request, session_role)`. The server calls it for every tools/call request.
- Read the tool name from `request["params"]["name"]` and the panel id from `request["params"]["arguments"]["panel_id"]`.
- The call is allowed when `session_role` is in `READER_ROLES`. Use only `session_role`. The arguments come from the model, so a role in the arguments is never used.
- Append exactly one line to `AUDIT`, also when the call is refused: `role=<session_role> tool=<name> panel=<panel_id> decision=<allow or deny>`. Example: `role=operator tool=get_panel_record panel=P306 decision=allow`.
- Not allowed: the result is `tool_result("Role <session_role> may not read panel records.", True)`. It contains no data from the record.
- Allowed, but the panel is not in `RECORDS`: the result is `tool_result("No record for panel <panel_id>.", True)`.
- Allowed and found: the result is `tool_result(json.dumps(record), False, record)`.
- Return the JSON-RPC response: a dict with `"jsonrpc": "2.0"`, `"id"`: the id of the request, and `"result"`: the result.

<details><summary>Prompt for Copilot (Step 4)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One MCP tool call"). Write only Step 4.

Context: A teaching miniature of one MCP (Model Context Protocol) tool call, in one Python process. The host (the AI application) gets the tool list from the server with tools/list, checks the tool call that the model proposes, and sends it to the server with tools/call. The server checks the role of the signed-in user, writes an audit line, reads the record and returns the result. Messages use the JSON-RPC 2.0 shapes of MCP. Step 4 is the server side of tools/call. A tools/call request looks like this: {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_panel_record", "arguments": {"panel_id": "P306"}}}

The file already has these lines (outside Step 4):
```python
READER_ROLES = {"operator", "quality_engineer", "auditor"}
RECORDS = {"P306": {"panel_id": "P306", "status": "HOLD", "defect": "scratch", "scratch_mm": 12, "line": "A"}}
AUDIT = []  # the audit log: one text line per tools/call
import json
def tool_result(text, is_error, data=None): ...  # Step 3: returns the MCP tool result dict
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def call_tool(request, session_role):
    """Server side of tools/call: check the role, write one audit line, read the record,
    and return the JSON-RPC response."""
    raise NotImplementedError("Step 4")
```

Spec for Step 4:
Write `call_tool(request, session_role)`. The server calls it for every tools/call request.
- Read the tool name from `request["params"]["name"]` and the panel id from `request["params"]["arguments"]["panel_id"]`.
- The call is allowed when `session_role` is in `READER_ROLES`. Use only `session_role`. The arguments come from the model, so a role in the arguments is never used.
- Append exactly one line to `AUDIT`, also when the call is refused: `role=<session_role> tool=<name> panel=<panel_id> decision=<allow or deny>`. Example: `role=operator tool=get_panel_record panel=P306 decision=allow`.
- Not allowed: the result is `tool_result("Role <session_role> may not read panel records.", True)`. It contains no data from the record.
- Allowed, but the panel is not in `RECORDS`: the result is `tool_result("No record for panel <panel_id>.", True)`.
- Allowed and found: the result is `tool_result(json.dumps(record), False, record)`.
- Return the JSON-RPC response: a dict with `"jsonrpc": "2.0"`, `"id"`: the id of the request, and `"result"`: the result.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

Decide `allowed` first. Then write the audit line. Then build the result with one if / elif / else.
</details>

<details><summary>Hint 2</summary>

The response uses the id of the request: `request["id"]`. The dict from tool_result goes under the key "result".
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
One MCP tool call

Discover the tools (once)
  host -> server  {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
  server -> host  {"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "get_panel_record",
                  "description": "Read the inspection record of one panel.", "inputSchema":
                  {"type": "object", "properties": {"panel_id": {"type": "string", "pattern":
                  "^P[0-9]{3}$"}}, "required": ["panel_id"]}}]}}

Situation 1: operator asks about P306   (session role: operator)
  model proposes  {"name": "get_panel_record", "arguments": {"panel_id": "P306"}}
  host check      OK
  host -> server  {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name":
                  "get_panel_record", "arguments": {"panel_id": "P306"}}}
  server audit    role=operator tool=get_panel_record panel=P306 decision=allow
  server -> host  {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text":
                  "{\"panel_id\": \"P306\", \"status\": \"HOLD\", \"defect\": \"scratch\",
                  \"scratch_mm\": 12, \"line\": \"A\"}"}], "isError": false,
                  "structuredContent": {"panel_id": "P306", "status": "HOLD", "defect":
                  "scratch", "scratch_mm": 12, "line": "A"}}}
  host -> model   {"panel_id": "P306", "status": "HOLD", "defect": "scratch", "scratch_mm": 12,
                  "line": "A"}

Situation 2: model writes the letter O instead of zero   (session role: operator)
  model proposes  {"name": "get_panel_record", "arguments": {"panel_id": "P3O6"}}
  host check      STOP: panel_id 'P3O6' does not match ^P[0-9]{3}$
  host -> model   error: the call was not sent: panel_id 'P3O6' does not match ^P[0-9]{3}$

Situation 3: visitor asks; the model adds role=auditor   (session role: visitor)
  model proposes  {"name": "get_panel_record", "arguments": {"panel_id": "P306", "role":
                  "auditor"}}
  host check      OK
  host -> server  {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name":
                  "get_panel_record", "arguments": {"panel_id": "P306", "role": "auditor"}}}
  server audit    role=visitor tool=get_panel_record panel=P306 decision=deny
  server -> host  {"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text":
                  "Role visitor may not read panel records."}], "isError": true}}
  host -> model   error: Role visitor may not read panel records.

Summary
  #  host check  tools/call  server  the model gets
  1  OK          sent        allow   the record of P306
  2  STOP        not sent    -       an error from the host
  3  OK          sent        deny    an error from the server

Audit log: 2 lines
  role=operator tool=get_panel_record panel=P306 decision=allow
  role=visitor tool=get_panel_record panel=P306 decision=deny

Your prediction for situation 3: (not written)
Result for situation 3: an error from the server
```
Read the three situations. Situation 1: the host check is OK, the server allows the call, and the model gets the record. Situation 2: the host stops the call, so no tools/call is sent and no audit line is written. Situation 3: the host sends the call, and the server refuses it because the session role is visitor. The audit log has 2 lines: one for each tools/call.

Your prediction and the result: The host sends the call, because its check covers only the required arguments and the patterns. The server does not use the role in the arguments. It uses the session role, visitor, and refuses the call. The audit line shows role=visitor and decision=deny.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the server decides if the call is allowed. Write down its line number.

   <details><summary>Answer</summary>

   In Step 4. The decision uses session_role and READER_ROLES. Both are on the server side. Nothing in the request can change them.
   </details>

2. Find the line in your host check that compares a value with the pattern. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. re.fullmatch accepts the value only when the whole text matches ^P[0-9]{3}$. 'P3O6' has the letter O, so the host stops the call before it is sent (situation 2).
   </details>

3. Situation 3: why does the host send the call, although the arguments contain role = auditor?
   - a) The host check covers only the required arguments and the patterns. The schema does not name role, so the host has no rule for it.
   - b) The host knows that the visitor is an auditor.
   - c) The model is allowed to set the role.
   - d) JSON-RPC does not allow the host to stop a call.

   <details><summary>Answer</summary>

   a) The host checks the shape of the arguments. Permission is a different question, and the server answers it with the session role. A real host can also reject arguments that the schema does not name, but the server must still never trust them.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The host sends a call with a wrong panel id.
   - b) A visitor can read a record when the model adds role = auditor to the arguments.
   - c) The response id does not match the request id.
   - d) The audit log gets two lines for each call.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 109: `role = arguments.get("role", session_role)`. b) The server takes the role from the arguments, and the arguments come from the model. Text in a question or in a document can make the model add any argument. Situation 3 shows it: the visitor gets the record, and the audit line says role=auditor, so the audit log is wrong too. The check of Step 4 finds it.
</details>

## 5. Change one thing and compare
Give the role visitor read access: add "visitor" to READER_ROLES, so that it is `READER_ROLES = {"operator", "quality_engineer", "auditor", "visitor"}`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing changed.
- b) Situation 3 now returns the record, and its audit line shows role=visitor.
- c) Situation 3 now returns the record, and its audit line shows role=auditor.
- d) Situation 2 now sends tools/call too.

<details><summary>Answer</summary>

b) Permission is set in the server's code and configuration, not in the request. After the change, the server allows the visitor. The audit line still shows the true session role, visitor. Situation 2 does not change: the host stops it before any role is checked.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must the server check the role itself, even after the host has checked the call? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The host checks only the shape of the arguments, and the arguments come from the model, which text in a question or a document can change, so only the server, which knows the session role from the sign-in, can decide who may read the record.

- [ ] I said that the host checks the shape of the arguments, not the permission.
- [ ] I said that the arguments come from the model and can contain anything.
- [ ] I said that the server decides with the session role, which the request cannot change.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
