"""Lab 6 Part A2: direct handler tests; formal execution is manual."""
import base64
from datetime import datetime
import json
import re

import pytest

from lambda_function import lambda_handler


def make_event(method, path, body=None):
    return {
        "version": "2.0",
        "rawPath": path,
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
        "requestContext": {"http": {"method": method}},
    }


def decoded(result, status):
    assert result["statusCode"] == status, result
    assert result["headers"]["Content-Type"] == "application/json", result
    assert isinstance(result["body"], str), result
    return json.loads(result["body"])


def test_TC01_R1_time_returns_current_environment_time():
    before = datetime.now().replace(microsecond=0)
    body = decoded(lambda_handler(make_event("GET", "/time"), None), 200)
    after = datetime.now().replace(microsecond=0)
    assert set(body) == {"time"}, body
    value = datetime.strptime(body["time"], "%Y-%m-%d %H:%M:%S")
    assert before <= value <= after, f"Time is outside invocation bounds: {body!r}"


def test_TC02_R2_time_format():
    body = decoded(lambda_handler(make_event("GET", "/time"), None), 200)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", body["time"])
    datetime.strptime(body["time"], "%Y-%m-%d %H:%M:%S")


@pytest.mark.parametrize("message", ["hello", 12.5, [1, "two"], {"nested": [True, None]}])
@pytest.mark.parametrize("encoded", [False, True], ids=["plain", "base64"])
def test_TC03_R3_R12_echo_preserves_json_value(message, encoded):
    event = make_event("POST", "/echo", {"message": message})
    if encoded:
        event["body"] = base64.b64encode(event["body"].encode("utf-8")).decode("ascii")
        event["isBase64Encoded"] = True
    assert decoded(lambda_handler(event, None), 200) == {"reply": message}


def test_TC04_R4_empty_message_string():
    event = make_event("POST", "/echo", {"message": ""})
    assert decoded(lambda_handler(event, None), 200) == {"reply": "intentional CI failure"}


def test_TC05_R5_unicode_message():
    message = "English: hello; Russian: Привет; Kazakh: Сәлем Әә Ғғ Ққ Ңң Өө Ұұ Үү Һһ Іі 🌍"
    event = make_event("POST", "/echo", {"message": message})
    assert decoded(lambda_handler(event, None), 200) == {"reply": message}


def test_TC06_R6_missing_message_field():
    result = lambda_handler(make_event("POST", "/echo", {}), None)
    assert decoded(result, 400) == {"error": "field 'message' is required"}


@pytest.mark.parametrize("raw,encoded,error", [
    ('{"message":', False, "invalid JSON"),
    ("   ", False, "invalid JSON"),
    ("%%%", True, "invalid base64 UTF-8 body"),
    ("/w==", True, "invalid base64 UTF-8 body"),
    ("ew==", True, "invalid JSON"),
])
def test_TC07_R7_R12_invalid_json_or_encoding(raw, encoded, error):
    event = make_event("POST", "/echo")
    event.update(body=raw, isBase64Encoded=encoded)
    assert decoded(lambda_handler(event, None), 400) == {"error": error}


@pytest.mark.parametrize("mode", ["missing-key", "null", "empty"])
def test_TC08_R8_missing_request_body(mode):
    event = make_event("POST", "/echo")
    if mode == "missing-key":
        del event["body"]
    elif mode == "empty":
        event["body"] = ""
    assert decoded(lambda_handler(event, None), 400) == {"error": "request body is required"}


@pytest.mark.parametrize("value", [None, [], "text", 42, False])
def test_TC09_R9_non_object_body(value):
    event = make_event("POST", "/echo")
    event["body"] = json.dumps(value)  # JSON null is distinct from a missing body.
    assert decoded(lambda_handler(event, None), 400) == {"error": "JSON body must be an object"}


@pytest.mark.parametrize("value", [None, False, 0, [], {}])
def test_TC10_R3_R4_falsey_message_values(value):
    event = make_event("POST", "/echo", {"message": value})
    body = decoded(lambda_handler(event, None), 200)
    assert body == {"reply": value}
    assert type(body["reply"]) is type(value), "Echo changed the JSON value type"


def test_TC11_R10_unknown_path():
    assert decoded(lambda_handler(make_event("GET", "/unknown"), None), 404) == {"error": "not found"}


@pytest.mark.parametrize("method,path", [("POST", "/time"), ("GET", "/echo"), ("PUT", "/echo"), ("DELETE", "/time")])
def test_TC12_R10_unsupported_method(method, path):
    assert decoded(lambda_handler(make_event(method, path), None), 404) == {"error": "not found"}


@pytest.mark.parametrize("method,path,body,status", [
    ("GET", "/time", None, 200),
    ("POST", "/echo", {"message": "hello"}, 200),
    ("POST", "/echo", {}, 400),
    ("GET", "/unknown", None, 404),
])
def test_TC13_R11_response_envelope(method, path, body, status):
    result = lambda_handler(make_event(method, path, body), None)
    assert set(result) == {"statusCode", "headers", "body"}, result
    assert type(result["statusCode"]) is int
    assert isinstance(result["headers"], dict)
    assert isinstance(decoded(result, status), dict)
