# Laboratory Work 6 Serverless Function and Automated Tests

Specification version: 5

## Purpose and scope

Part A provides a Python 3.12 serverless function and direct-call pytest tests.
The function supports GET /time and POST /echo using AWS Lambda HTTP API payload
format 2.0. Variant B-2 adds a local HTTP adapter without changing the function
contract. Part C defines a GitHub Actions test-and-package workflow; the manual
green/red/recovered experiments remain pending. No cloud deployment, measured
CI result, report or final submission archive is included here.

## Execution model and event format

Entry point: `lambda_function.lambda_handler(event, context)`.

The caller supplies an HTTP API 2.0 event. Routing uses
`event.requestContext.http.method` and `event.rawPath`; context is accepted but
unused. The body is a JSON-encoded string, not an already decoded dictionary.
`isBase64Encoded` defaults to false. If true, the body is decoded as base64 and
then UTF-8 before JSON parsing. Invalid encoding returns 400. Other gateway event
metadata is ignored. The handler does not require credentials or network access.

Example event:

```json
{
  "version": "2.0",
  "rawPath": "/echo",
  "body": "{\"message\":\"hello\"}",
  "isBase64Encoded": false,
  "requestContext": {"http": {"method": "POST"}}
}
```

## API contracts

| Method and path | Request | Status and decoded body |
|---|---|---|
| GET /time | No body required | 200: {"time":"YYYY-MM-DD HH:MM:SS"}, computed at invocation |
| POST /echo | JSON object with a message field | 200: {"reply": original message value} |
| Any other method/path combination | Any body | 404: {"error":"not found"} |

Contract change: the Lab 6 assignment explicitly requires the echo response key
`reply`; Lab 5 used `message`. This is an intentional API change, not an unchanged
contract. /time includes only time and does not include served_by.

The current execution environment's local time is formatted to second precision;
it is not a hardcoded timestamp or a guaranteed client timezone. message presence
is checked by key membership. Empty string, null, false, zero, numbers, strings,
arrays and objects are valid message values and retain their JSON types and values.
Unicode must remain unchanged after decoding the response body.

## Validation and errors

Validation applies only to POST /echo. It follows this order:

| Condition | Status | Decoded body |
|---|---|---|
| Missing body key, null, empty body string or a non-string event body | 400 | {"error":"request body is required"} |
| Invalid base64 or invalid UTF-8 when isBase64Encoded is true | 400 | {"error":"invalid base64 UTF-8 body"} |
| Malformed JSON, including whitespace-only content | 400 | {"error":"invalid JSON"} |
| Decoded JSON is not an object, including the JSON literal null | 400 | {"error":"JSON body must be an object"} |
| Object does not contain message | 400 | {"error":"field 'message' is required"} |

An event body of null means no request body, while the body string "null" is
valid JSON with a non-object value. They are distinct validation cases. Unsupported
methods return 404 rather than 405, following the assignment. Paths and methods
are matched exactly; no trailing-slash or method-case normalization is performed.

## Response envelope

Every handler result has exactly these fields:

```json
{
  "statusCode": 200,
  "headers": {"Content-Type":"application/json"},
  "body": "{\"reply\":\"hello\"}"
}
```

statusCode is an integer, headers is a dictionary, and body is a JSON-encoded
string. It must be decoded once to obtain the response object. Escaped Unicode in
the encoded body is valid; preservation is evaluated after decoding.

## Numbered requirements and test traceability

| Requirement | Contract | Prepared tests |
|---|---|---|
| R1 | GET /time returns 200 with the current execution-environment time and no served_by. | TC01 |
| R2 | The time value is a valid YYYY-MM-DD HH:MM:SS string. | TC02 |
| R3 | Valid POST /echo returns 200 with reply equal to the original message JSON value. | TC03, TC10 |
| R4 | Empty and falsey message values are valid; key presence must not use truthiness. | TC04, TC10 |
| R5 | Unicode message content is preserved after response JSON decoding. | TC05 |
| R6 | A JSON object without message returns 400 with the specified error. | TC06 |
| R7 | Malformed JSON returns 400 with the specified error. | TC07 |
| R8 | Missing or empty request bodies return 400 with the specified error. | TC08 |
| R9 | Non-object JSON bodies return 400 with the specified error. | TC09 |
| R10 | Unknown paths and unsupported method/path combinations return 404 with not found JSON. | TC11, TC12 |
| R11 | Every response uses an integer statusCode, JSON Content-Type and string body containing a JSON object. | TC13; shared assertions in all cases |
| R12 | HTTP API 2.0 plain and base64 UTF-8 JSON bodies are supported; invalid encoding returns 400. | TC03, TC07 |
| R13 | The handler is stateless and uses only the Python 3.12 standard library; no server, network, files or credentials are needed. | Static source/import review |
| R14 | Independent pytest cases directly call lambda_handler(event, None), covering TC01–TC13 and mapping each case to a requirement. | Static test-module and traceability review; manual suite execution pending |
| R15 | local_runner.py binds 127.0.0.1:8000 only when executed directly, prints its URL and closes its server socket on Ctrl+C. | Static main-guard/lifecycle review; manual execution pending |
| R16 | The adapter reads Content-Length bytes, decodes UTF-8, separates URL path/query and calls lambda_handler(event, None) with HTTP API 2.0 fields. | Static event-construction review; manual HTTP scenarios pending |
| R17 | Lambda status/headers/body are forwarded, with UTF-8 encoding and byte Content-Length; HEAD omits the body as required by HTTP. | Static response-conversion review; manual HTTP inspection pending |
| R18 | Supported and unsupported HTTP methods reach the existing handler; its method/path 404 behavior is preserved. | Static dispatch review; manual unsupported-method request pending |
| R19 | Malformed body framing, invalid UTF-8 or a body-read timeout returns a transport-level JSON 400 without terminating server operation. | Static transport-error review; runtime verification pending |
| R20 | Every push to lab6 triggers ci-cd; main is not a trigger and no path filter suppresses lab6 pushes. | Static trigger review; manual E1–E3 runs pending |
| R21 | test uses ubuntu-latest, Python 3.12 and requirements-test.txt. | Static workflow/dependency-path review; manual job logs pending |
| R22 | python -m pytest -v executes the complete suite; nonzero status fails test without suppression. | Static command review; manual E1/E2/E3 outcomes pending |
| R23 | package declares needs: test and runs only after successful testing; failed tests skip packaging. | Static dependency review; manual green/red comparison pending |
| R24 | Both jobs check out github.sha; lambda_function.zip contains only lambda_function.py at its root. | Static checkout/ZIP-input review; manual artifact inspection pending |
| R25 | package uploads lambda-package and fails if the expected ZIP is missing. | Static upload/error-policy review; manual download pending |
| R26 | Permissions are contents: read only; no hardcoded credentials or AWS deployment. Future deployment uses Secrets or short-lived federation. | Static workflow source review |
| R27 | E1 green, E2 real assertion failure and E3 recovered green retain separate ordinary commits and runs; no amend/squash/force-push erases E2. | Manual Git/Actions history inspection pending |

## Test case catalogue

Expected outcomes only; no actual results or Pass/Fail verdicts are recorded.

| ID | Type | Input | Expected outcome |
|---|---|---|---|
| TC01 | Functional | GET /time | 200; time falls between invocation bounds, no other fields |
| TC02 | Functional | GET /time | 200; regex and calendar-valid timestamp |
| TC03 | Functional | Message string, number, array or object; plain/base64 event body | 200; exact reply value |
| TC04 | Edge | message = empty string | 200; empty reply |
| TC05 | Edge | English, Russian, Kazakh and emoji message | 200; exact Unicode reply |
| TC06 | Negative | Empty JSON object | 400; missing-message error |
| TC07 | Negative | Malformed JSON, whitespace, malformed base64, invalid UTF-8 or base64-encoded malformed JSON | 400; corresponding parse/encoding error |
| TC08 | Negative | Missing body key, null body or empty body string | 400; body-required error |
| TC09 | Negative | Body decodes to null, list, string, number or boolean | 400; object-required error |
| TC10 | Edge | message = null, false, zero, empty array or empty object | 200; exact value and JSON type |
| TC11 | Negative | GET /unknown | 404; not found |
| TC12 | Negative | POST /time, GET/PUT /echo, DELETE /time | 404; not found |
| TC13 | Functional / contract | Representative 200, 400 and 404 events | Correct envelope, JSON string body and Content-Type |

## Variant B-2 local HTTP adapter

local_runner.py is an invocation adapter, not another application. Its implementation
imports the existing lambda_handler and response helper. It contains no /time or
/echo implementation and does not parse application JSON or validate message.
The handler's R1–R14 contracts and Part A tests remain unchanged.

The adapter binds 127.0.0.1:8000 using the standard-library HTTPServer. It maps the
incoming command to requestContext.http.method; rawPath is urlsplit(request-target).path
and rawQueryString is the separate query. body is the UTF-8-decoded Content-Length
bytes, or None for no body. version is 2.0 and isBase64Encoded is false. It invokes
lambda_handler(event, None) and converts its result to an HTTP response. Header
values and status are forwarded; Content-Length is computed from UTF-8 response
bytes. HEAD still invokes the handler but has no response body on the wire.

Invalid/negative/duplicate Content-Length, premature end-of-body, invalid UTF-8,
unsupported Transfer-Encoding and body-read inactivity timeout are HTTP transport
errors. They return 400 through the existing JSON response helper. A 5s socket
inactivity timeout bounds body reads; it is not a whole-request deadline. Normal
missing-message and invalid-JSON errors are still generated by lambda_handler
with exactly the existing error bodies. Malformed HTTP request lines or headers
may be rejected by the standard-library HTTP parser before event construction.

The local server handles one request at a time, closes each response connection,
and prints a startup URL. Ctrl+C unwinds serve_forever and closes the server socket.
No HTTP server starts when local_runner is imported. This is a local educational
emulation of the invocation interface, not AWS Lambda infrastructure, autoscaling,
cold-start behavior, authentication, isolation or production API Gateway emulation.
Actual HTTP validation is pending and must not be inferred from syntax checks.

## Part C CI CD workflow

.github/workflows/ci.yml runs on push to lab6. test and package each run on
ubuntu-latest and check out the explicit triggering github.sha. test installs
requirements-test.txt under Python 3.12 and runs the full pytest suite. Nonzero
pytest status fails the job; there is no continue-on-error or failure-masking command.

package declares needs: test and no overriding always condition. Successful tests
permit packaging; failed tests skip package and produce no artifact for that run.
`zip lambda_function.zip lambda_function.py` explicitly includes one root-level
file. No local runner, tests, screenshots, reports, environments, caches, Git
metadata or credentials are included. upload-artifact@v4 publishes lambda-package
from lambda_function.zip with if-no-files-found: error. The deployment ZIP is
not the final laboratory submission archive.

Permissions are contents: read, with no additional write scope or application
secrets. No AWS deployment is configured. Future deployment must use GitHub
Actions Secrets or short-lived federated credentials, not hardcoded keys.

README documents three future manual experiments: E1 commits/pushes valid code,
E2 changes an existing assertion to a wrong expected value and commits/pushes it,
and E3 restores it via a new revert commit and pushes again. Inspect each run's
SHA, job outcomes and artifacts on GitHub. An older run's artifact is not evidence
for a failed run. Retain all three commits and runs, without amend/squash/force-push.
No experimental commit, intentional failure, pipeline execution or measured result
was produced during preparation.

## Runtime assumptions and verification boundary

- Python 3.12 is the target runtime. pytest is the only external test dependency;
  the handler has no external runtime dependencies.
- The gateway supplies the HTTP API 2.0 envelope; arbitrary corrupt nested event
  metadata and payload format 1.0 are outside the contract.
- Requests contain JSON-compatible message values, without non-finite numbers or
  cyclic Python objects. No persistence or identity between invocations is required.
- No mocks of the handler or time provider are used. Tests construct independent
  events and compare invocation-time bounds rather than assuming today's date.
- Static review, syntax validation and module import checks are allowed now.
  Formal pytest execution and actual evidence are left to the student.
- Variant B-2 implementation is prepared; server startup and HTTP scenarios remain
  manual. The Part C workflow is prepared, but E1–E3 execution, deployment, new
  screenshots, a final report and final submission packaging remain pending.

Event-format reference: [AWS HTTP API Lambda integration documentation](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html).
