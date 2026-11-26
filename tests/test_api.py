"""Part C1 HTTP integration cases through nginx; run manually on a ready stack."""
import os
import re
import uuid
from datetime import datetime

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8080").rstrip("/")
HTTP_TIMEOUT = (3, 10)  # Connect and read timeout in seconds.
API_HOSTNAMES = {"api1", "api2", "api3"}


def api_request(method, path, **kwargs):
    return requests.request(method, BASE_URL + path, timeout=HTTP_TIMEOUT, **kwargs)


def expect_status(response, expected):
    assert response.status_code == expected, (
        f"{response.request.method} {response.url}: expected HTTP {expected}, "
        f"received {response.status_code}; body={response.text[:500]!r}"
    )


def check_record(data, text, record_id=None):
    assert set(data) == {"id", "text", "served_by"}, f"Unexpected record fields: {data!r}"
    assert isinstance(data["id"], str), f"Record id is not a string: {data!r}"
    assert str(uuid.UUID(data["id"])) == data["id"], f"Non-canonical UUID: {data['id']!r}"
    assert data["text"] == text, f"Stored text changed: {data!r}"
    assert data["served_by"] in API_HOSTNAMES, f"Unknown API hostname: {data!r}"
    if record_id is not None:
        assert data["id"] == record_id, f"Retrieved a different record: {data!r}"


def create_record(text):
    response = api_request("POST", "/records", json={"text": text})
    expect_status(response, 201)
    data = response.json()
    check_record(data, text)
    return data


def read_record(record):
    response = api_request("GET", f"/records/{record['id']}")
    expect_status(response, 200)
    data = response.json()
    check_record(data, record["text"], record["id"])
    return data


def test_TC01_R1_time_has_correct_format():
    response = api_request("GET", "/time")
    expect_status(response, 200)
    value = response.json().get("time")
    assert isinstance(value, str), f"Expected a time string, got {value!r}"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", value), (
        f"Unexpected timestamp format: {value!r}"
    )
    datetime.strptime(value, "%Y-%m-%d %H:%M:%S")


def test_TC02_R1_time_reports_api_hostname():
    response = api_request("GET", "/time")
    expect_status(response, 200)
    data = response.json()
    assert data.get("served_by") in API_HOSTNAMES, f"Unknown or missing served_by: {data!r}"


def test_TC03_R2_echo_preserves_message():
    message = "echo-" + str(uuid.uuid4())
    response = api_request("POST", "/echo", json={"message": message})
    expect_status(response, 200)
    assert response.json() == {"message": message}, "Echo did not preserve the message"


def test_TC04_R19_create_record_returns_uuid_text_and_hostname():
    create_record("TC04-" + str(uuid.uuid4()))


def test_TC05_R20_retrieve_own_record():
    record = create_record("TC05-" + str(uuid.uuid4()))
    read_record(record)


def test_TC06_R22_missing_text_returns_400():
    response = api_request("POST", "/records", json={})
    expect_status(response, 400)
    assert response.json() == {"error": "field 'text' must be a string"}


@pytest.mark.parametrize("text", [None, 42, True, [], {}],
                         ids=["null", "number", "boolean", "array", "object"])
def test_TC07_R23_invalid_text_type_returns_400(text):
    response = api_request("POST", "/records", json={"text": text})
    expect_status(response, 400)
    assert response.json() == {"error": "field 'text' must be a string"}


def test_TC08_R21_malformed_json_returns_400():
    response = api_request("POST", "/records", data='{"text":',
                           headers={"Content-Type": "application/json"})
    expect_status(response, 400)
    assert response.json() == {"error": "field 'text' must be a string"}


def test_TC09_R25_unknown_uuid_returns_404():
    record_id = str(uuid.uuid4())
    response = api_request("GET", f"/records/{record_id}")
    expect_status(response, 404)
    assert response.json() == {"error": "record not found"}


def test_TC10_R19_R20_R24_empty_text_round_trip():
    record = create_record("")
    read_record(record)


def test_TC11_R19_R20_R24_unicode_text_round_trip():
    text = "Russian: Привет; Kazakh: Сәлем Әә Ғғ Ққ Ңң Өө Ұұ Үү Һһ Іі; English: Hello\n"
    record = create_record(text)
    read_record(record)


def test_TC12_R20_R31_cross_replica_retrieval():
    record = create_record("TC12-" + str(uuid.uuid4()))
    creator = record["served_by"]
    observed = set()
    for _ in range(12):
        retrieved = read_record(record)
        observed.add(retrieved["served_by"])
        if retrieved["served_by"] != creator:
            return
    pytest.fail(
        f"Cross-replica retrieval not demonstrated after 12 GET requests: "
        f"creator={creator!r}, readers={sorted(observed)!r}, id={record['id']!r}"
    )
