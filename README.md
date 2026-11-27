# Laboratory Work 6 A Serverless Function and CI CD

Part A implements a small Python 3.12 serverless function and automated tests.
It accepts HTTP API payload 2.0 events and returns an explicit Lambda response
envelope. The handler has zero external runtime dependencies and can be invoked
locally without a server, cloud account, credentials or network access.

Part A implementation and tests are prepared. Variant B-2 adds a local HTTP
adapter for the existing handler. Runtime verification is manual; the agent has
not started the server or repeated the Part A tests. Part C now provides a
GitHub Actions test-and-package workflow; its green/red/recovered experiments
remain manual and unexecuted by the agent. No cloud deployment is configured.
The version 5 contract and full expected-outcome catalogue are in [spec.md](spec.md).

## Technologies and architecture

Python 3.12 standard library for the function; pytest for automated testing.

```text
HTTP API 2.0 event -> lambda_handler(event, context) -> JSON response envelope
pytest event helper -> lambda_handler(event, None) -> response assertions
Local HTTP request -> local_runner.py -> same handler -> local HTTP response
```

Entry point for a later Lambda configuration: `lambda_function.lambda_handler`.
The implementation does not start an HTTP server and does not retain business
state between calls. The context argument is unused.

## Project structure

```text
.
|-- .gitignore
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|-- README.md
|-- spec.md
|-- lambda_function.py
|-- local_runner.py
|-- requirements-test.txt
|-- tests/
|   `-- test_handler.py
`-- screenshots/        Student-collected HTTP evidence
```

The screenshots directory contains student-collected HTTP evidence, preserved
unchanged. Preparing CI generates no new evidence. The standard-library handler
needs no runtime requirements file.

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

## Variant B-2 local HTTP execution without AWS

[local_runner.py](local_runner.py) uses Python 3.12's http.server and urllib.parse.
It binds only to http://127.0.0.1:8000. No extra runtime packages or credentials are
required. The adapter reads the number of bytes declared by Content-Length,
decodes UTF-8 and constructs an HTTP API 2.0 event with:

- rawPath from the URL path only, excluding the query string;
- rawQueryString from the URL query;
- body as a string, or None when absent;
- requestContext.http.method from the incoming method;
- version = 2.0 and isBase64Encoded = false.

It invokes the existing lambda_handler(event, None). It then forwards statusCode,
headers and the UTF-8-encoded response body, adding Content-Length in bytes.
HEAD is forwarded too, but HTTP semantics require omitting its response body.
Other methods, including PUT/DELETE/PATCH/OPTIONS, reach the handler and return
its 404 rather than the adapter's default 501. There is no /time or /echo business
logic in the adapter: route selection, JSON validation and reply generation stay
in lambda_function.py.

Transport-level errors such as malformed/duplicate Content-Length, incomplete
bodies or invalid UTF-8 produce a JSON 400 using the existing response helper.
Incomplete body reads have a 5s socket inactivity timeout. Transfer-Encoding is
not supported; use Content-Length. Connections are closed after each response.
These framing checks are separate from the unchanged application error contracts.

Start the server in terminal A, from the repository root, using Python 3.12:

```powershell
py -3.12 local_runner.py
```

A startup message prints the URL. Stop it with Ctrl+C; the server socket is closed
on exit. The main guard prevents binding or serving when the module is imported.

In terminal B, use curl.exe (not the PowerShell curl alias) to display status lines,
headers and bodies. These commands are instructions for the student, not recorded
successful results:

```powershell
# Expected: HTTP 200 and a current time string; query parameters do not affect routing.
curl.exe -i "http://127.0.0.1:8000/time?source=manual"

# Expected: HTTP 200 and {"reply":"hello"}.
# Piping JSON avoids native-command quote differences between PowerShell versions.
'{"message":"hello"}' | curl.exe -i -X POST "http://127.0.0.1:8000/echo" -H "Content-Type: application/json" --data-binary '@-'

# Expected: HTTP 400 and {"error":"field 'message' is required"}.
'{}' | curl.exe -i -X POST "http://127.0.0.1:8000/echo" -H "Content-Type: application/json" --data-binary '@-'

# Expected: HTTP 400 and {"error":"invalid JSON"}.
'{"message":' | curl.exe -i -X POST "http://127.0.0.1:8000/echo" -H "Content-Type: application/json" --data-binary '@-'

# Expected: HTTP 404 and {"error":"not found"}.
curl.exe -i "http://127.0.0.1:8000/unknown"

# Expected: HTTP 404 for an unsupported method/path combination.
curl.exe -i -X PUT "http://127.0.0.1:8000/echo"
```

For a Unicode request, pass explicit UTF-8 bytes from PowerShell:

```powershell
$body = @{ message = 'Hello / Привет / Сәлем' } | ConvertTo-Json -Compress
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/echo' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
```

The expected decoded reply preserves that text. None of these HTTP scenarios has
been executed by the agent. The adapter emulates the HTTP invocation interface;
it does not reproduce actual AWS Lambda infrastructure, automatic scaling,
isolation, cold starts or production API Gateway behavior. It is a single-process,
sequential local educational server. CI/CD experiments are a separate manual step.

## Part C GitHub Actions test and package workflow

[.github/workflows/ci.yml](.github/workflows/ci.yml) is named ci-cd and runs on
**every push to lab6**, without a path filter. It does not trigger on main.

1. test checks out the triggering `${{ github.sha }}`, sets up Python 3.12 on
   ubuntu-latest, installs requirements-test.txt and runs `python -m pytest -v`.
   Test failures retain their nonzero exit status; no continue-on-error is used.
2. package has `needs: test` and no condition overriding the default success
   dependency. It is skipped if testing fails. It checks out the same triggering
   SHA and runs `zip lambda_function.zip lambda_function.py`.
3. actions/upload-artifact uploads lambda_function.zip as lambda-package.
   `if-no-files-found: error` fails the job if the archive is absent.

The deployment ZIP contains **only lambda_function.py at its root**. The local
runner, tests, screenshots, reports, environments, caches, Git metadata and
credentials are excluded by the explicit one-file command. No runtime packages
are needed. The downloaded Actions artifact contains this deployment ZIP;
it is distinct from a final laboratory submission archive.

Permissions are limited to `contents: read`. No AWS deployment or repository
secrets are required. A future real deployment would use GitHub Actions Secrets
or short-lived federated credentials (for example OIDC), never hardcoded keys.
This exercise stops at testing and artifact delivery.

After a manual push, open the repository's **Actions** tab, select **ci-cd**, and
open the run matching the commit SHA. Inspect test/package logs. For a successful
package job, find **Artifacts** on the run summary and download **lambda-package**.
Inspect the inner lambda_function.zip to confirm its one-file root layout.
For a failed run, inspect that run's own artifact list; an earlier green run's
artifact does not count as one produced by the failed run.

References: [GitHub job dependencies](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs),
[upload-artifact behavior](https://github.com/actions/upload-artifact).

## Manual CI experiments E1 E2 and E3

These commands are for the student to execute manually from the repository root.
The agent has not executed them, changed an assertion, committed an experiment
or pushed anything. Wait for each run to finish before starting the next one.
Preserve all three commits and run URLs; do not amend, squash or force-push E2 away.

### E1 green pipeline

Review and commit the valid implementation/workflow, then push lab6. Review the
remote destination and staged changes before committing:

```powershell
git switch lab6
git status
git remote -v
git add -A
git diff --cached --stat
git commit -m "ci(lab6): add test and package workflow"
git push --set-upstream origin lab6
git rev-parse HEAD
```

In Actions, verify test and package both succeed and this run contains lambda-package.
Record the actual SHA, run URL and result. No success is pre-filled here. Resolve
any unrelated failure before proceeding to E2.

### E2 deliberately failing assertion

After E1 succeeds, start with a clean working tree. Change only TC04's expected
reply from an empty string to a non-empty string. This is a real assertion mismatch,
not broken syntax, dependency installation or workflow configuration:

```powershell
@'
from pathlib import Path
path = Path("tests/test_handler.py")
text = path.read_text(encoding="utf-8")
correct = 'assert decoded(lambda_handler(event, None), 200) == {"reply": ""}'
wrong = 'assert decoded(lambda_handler(event, None), 200) == {"reply": "intentional CI failure"}'
if text.count(correct) != 1:
    raise SystemExit("Expected exactly one original TC04 assertion; inspect before editing")
path.write_text(text.replace(correct, wrong), encoding="utf-8")
'@ | py -3.12 -
if ($LASTEXITCODE -ne 0) { throw 'Assertion edit failed; do not commit' }

git diff -- tests/test_handler.py
git add tests/test_handler.py
git commit -m "test(lab6): demonstrate failing echo assertion"
if ($LASTEXITCODE -ne 0) { throw 'Red experiment commit failed' }
$redCommit = git rev-parse HEAD
$redCommit
git push origin lab6
```

Wait for this run and verify test fails at the intentional assertion, package is
skipped and this failed run has no lambda-package artifact. Retain $redCommit and
the run URL. Do not fix the test before inspecting that run. If it fails for a
different reason, report the actual cause rather than claiming E2 succeeded.

### E3 recovered green pipeline

Use the same terminal so $redCommit still holds E2's dedicated commit hash. If
using another terminal, assign its exact recorded hash to $redCommit first.
With a clean worktree, revert that commit to restore the correct assertion with
a new commit, keeping the deliberately failing commit in history:

```powershell
git status
git show --stat $redCommit
git revert --no-edit $redCommit
if ($LASTEXITCODE -ne 0) { throw 'Revert incomplete; resolve before pushing' }
git push origin lab6
git rev-parse HEAD
git log -3 --oneline
```

Verify that the new run has passing tests, successful packaging and a new
lambda-package artifact. All three results must be observed on GitHub; local
YAML validation is not a CI run or proof of passing tests.

## Static validation at this stage

Source/configuration review and Python syntax parsing are permitted without
starting the adapter, invoking test functions or executing workflow commands.
YAML structure, trigger, dependencies and ZIP inputs can be inspected without
creating an archive. Importability is not evidence
that test assertions or HTTP scenarios passed.
Formal pytest execution, screenshots and any measured results must be collected
separately by the student. No results are pre-filled in the specification.

## Limitations and pending work

This stage assumes the HTTP API 2.0 gateway envelope and JSON-compatible inputs.
It provides no persistence, authentication or host-independent timezone promise.
Variant B-2 and the Part C workflow are implemented. Runtime verification and
GitHub green/red/recovered runs are manual. Do not infer deployment or CI/CD
success from local validation. No cloud deployment or final submission packaging
is performed at this stage.
