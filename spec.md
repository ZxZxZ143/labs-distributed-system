# Laboratory Work 6 Serverless Function and Automated Tests

Specification version: 5

## Purpose and scope

Part A provides a Python 3.12 serverless function and direct-call pytest tests.
The function supports GET /time and POST /echo using AWS Lambda HTTP API payload
format 2.0. Part B and Part C are pending. No deployment, server, local runner,
CI workflow, measured test result, report or submission archive is included here.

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
- Parts B/C, deployment, CI/CD, screenshots, a final report and packaging are pending.

Event-format reference: [AWS HTTP API Lambda integration documentation](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html).
