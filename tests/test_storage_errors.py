"""Part C1 isolated error contracts; these tests do not demonstrate failover."""
import importlib.util
from pathlib import Path
import sys
import uuid
from unittest.mock import MagicMock, Mock

import pymongo
from pymongo.errors import PyMongoError
import pytest


@pytest.fixture
def api_module(monkeypatch):
    # Replace the constructor BEFORE import: no real MongoClient or monitor threads.
    fake_client = MagicMock()
    monkeypatch.setattr(pymongo, "MongoClient", Mock(return_value=fake_client))
    monkeypatch.setenv("MONGO_URI", "mongodb://127.0.0.1:27017/?replicaSet=rs0")

    path = Path(__file__).resolve().parents[1] / "app" / "app.py"
    name = "lab5_isolated_storage_api"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    module.app.config["TESTING"] = True
    return module


def test_TC13_R26_insert_error_returns_503_json(api_module, monkeypatch):
    insert = Mock(side_effect=PyMongoError("simulated insert failure"))
    monkeypatch.setattr(api_module.records, "insert_one", insert)
    with api_module.app.test_client() as client:
        response = client.post("/records", json={"text": "storage error case"})
    assert response.status_code == 503, f"Expected 503, got {response.status_code}"
    assert response.get_json() == {"error": "storage unavailable"}, (
        f"Unexpected storage error body: {response.get_data(as_text=True)!r}"
    )
    insert.assert_called_once()


def test_TC14_R26_lookup_error_returns_503_json(api_module, monkeypatch):
    find = Mock(side_effect=PyMongoError("simulated lookup failure"))
    monkeypatch.setattr(api_module.records, "find_one", find)
    record_id = str(uuid.uuid4())
    with api_module.app.test_client() as client:
        response = client.get(f"/records/{record_id}")
    assert response.status_code == 503, f"Expected 503, got {response.status_code}"
    assert response.get_json() == {"error": "storage unavailable"}, (
        f"Unexpected storage error body: {response.get_data(as_text=True)!r}"
    )
    find.assert_called_once_with({"_id": record_id})
