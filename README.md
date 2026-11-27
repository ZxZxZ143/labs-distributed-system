# Laboratory Work 6 A Serverless Function and CI CD

Part A implements a small Python 3.12 serverless function and automated tests.
It accepts HTTP API payload 2.0 events and returns an explicit Lambda response
envelope. The handler has zero external runtime dependencies and can be invoked
locally without a server, cloud account, credentials or network access.

Part A implementation and tests are prepared. Formal tests have not been run by
the agent. **Part B and Part C are pending.** No local runner, deployment, CI
workflow, screenshots, report or submission archive is implemented at this stage.
The version 5 contract and full expected-outcome catalogue are in [spec.md](spec.md).

## Technologies and architecture

Python 3.12 standard library for the function; pytest for automated testing.

```text
HTTP API 2.0 event -> lambda_handler(event, context) -> JSON response envelope
pytest event helper -> lambda_handler(event, None) -> response assertions
```

Entry point for a later Lambda configuration: `lambda_function.lambda_handler`.
The implementation does not start an HTTP server and does not retain business
state between calls. The context argument is unused.

## Project structure

```text
.
|-- .gitignore
|-- README.md
|-- spec.md
|-- lambda_function.py
|-- requirements-test.txt
|-- tests/
|   `-- test_handler.py
`-- screenshots/
    `-- .gitkeep
```

The empty screenshots directory is reserved for evidence collected manually in a
later step. The standard-library handler needs no runtime requirements file.

## Endpoints and examples

| Method / path | Input | Decoded response body |
|---|---|---|
| GET /time | No body | 200: {"time":"YYYY-MM-DD HH:MM:SS"} |
| POST /echo | JSON object with message | 200: {"reply": original value} |
| Any unsupported method/path combination | Any | 404: {"error":"not found"} |

The time is computed from the execution environment at invocation. It contains no
served_by field. Lab 6 intentionally uses **reply**, whereas Lab 5 used message
in its echo response. Empty strings, Unicode and JSON values such as null, false,
zero, arrays and objects are preserved when supplied as the message field.

Example input event, not a recorded invocation:

```json
{
  "version": "2.0",
  "rawPath": "/echo",
  "body": "{\"message\":\"hello\"}",
  "isBase64Encoded": false,
  "requestContext": {"http": {"method": "POST"}}
}
```

Expected response:

```json
{
  "statusCode": 200,
  "headers": {"Content-Type":"application/json"},
  "body": "{\"reply\":\"hello\"}"
}
```

body is a JSON string, not a dictionary. Decode it with json.loads to read reply.
The handler also decodes base64 UTF-8 bodies when isBase64Encoded is true, as
allowed by HTTP API 2.0. Invalid JSON/encoding, absent body, non-object JSON and
missing message return 400 with a descriptive JSON error. Exact error messages
and requirement-to-test links are documented in the specification.

## Prepare Python 3.12 and run tests manually

From the repository root in Windows PowerShell:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements-test.txt
python -m pytest -v
```

Use a Python 3.12 virtual environment. If an inherited .venv uses a different
Python version, preserve that environment if needed and create a fresh one with
3.12 before following these commands; do not silently use the old interpreter.
If activation is restricted, invoke the environment interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -v
```

The student executes these test commands manually. Tests invoke the real handler
directly with context=None; no HTTP client or server is involved. The 13 logical
cases cover positive routes, time formatting, empty/Unicode/falsey values,
invalid inputs, unknown routes and the complete response envelope. Parameterized
cases exercise multiple JSON values and plain/base64 request bodies.

## Static validation at this stage

Syntax parsing and a test-module import check may be performed without invoking
any test functions. Importability is not evidence that test assertions passed.
Formal pytest execution, screenshots and any measured results must be collected
separately by the student. No results are pre-filled in the specification.

## Limitations and pending work

This stage assumes the HTTP API 2.0 gateway envelope and JSON-compatible inputs.
It provides no persistence, authentication or host-independent timezone promise.
Parts B and C remain unimplemented. Do not infer deployment or CI/CD success from
local source validation or import checks.
