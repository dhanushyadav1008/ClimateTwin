import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_districts_endpoint_returns_200():
    response = client.get("/api/v1/districts")
    assert response.status_code == 200


def test_districts_endpoint_returns_loaded_districts():
    """
    Assumes the IMD ETL slice has already been run at least once against
    this DB (as it will be in CI / local dev flow before this test runs).
    """
    response = client.get("/api/v1/districts")
    body = response.json()

    assert body["count"] >= 3
    district_names = {d["district_name"] for d in body["districts"]}
    assert {"Pune", "Mumbai City", "Kolhapur"}.issubset(district_names)


def test_districts_have_raw_record_counts():
    response = client.get("/api/v1/districts")
    body = response.json()

    for d in body["districts"]:
        assert d["raw_record_count"] >= 0
        assert d["state_name"] == "Maharashtra"
        assert d["state_code"] == "MH"
