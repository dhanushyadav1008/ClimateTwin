import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_refresh_returns_200_for_valid_state():
    response = client.post("/twin/MH/refresh")
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "Maharashtra"
    assert body["keys_processed"] >= 15


def test_refresh_returns_404_for_unknown_state():
    response = client.post("/twin/XX/refresh")
    assert response.status_code == 404


def test_list_district_summaries_returns_all_districts():
    client.post("/twin/MH/refresh")
    response = client.get("/twin/MH/districts")
    assert response.status_code == 200
    body = response.json()

    assert body["state"] == "Maharashtra"
    assert body["district_count"] == 3
    names = {d["district_name"] for d in body["districts"]}
    assert names == {"Pune", "Mumbai City", "Kolhapur"}


def test_list_district_summaries_returns_latest_snapshot_only():
    """Each district should show ONE snapshot (the most recent date), not full history."""
    client.post("/twin/MH/refresh")
    response = client.get("/twin/MH/districts")
    body = response.json()

    pune = next(d for d in body["districts"] if d["district_name"] == "Pune")
    assert pune["latest_snapshot"]["date"] == "2024-07-05"  # last date in sample data
    assert "snapshots" not in pune  # confirms this is summary, not full timeline


def test_list_district_summaries_404_for_unknown_state():
    response = client.get("/twin/ZZ/districts")
    assert response.status_code == 404


def test_get_district_snapshots_returns_data():
    client.post("/twin/MH/refresh")  # ensure snapshots exist
    response = client.get("/twin/MH/districts/Pune")
    assert response.status_code == 200
    body = response.json()
    assert body["district"] == "Pune"
    assert body["snapshot_count"] == 5


def test_get_district_snapshots_includes_quality_and_confidence_fields():
    client.post("/twin/MH/refresh")
    response = client.get("/twin/MH/districts/Mumbai City")
    body = response.json()

    snapshot_with_missing_rainfall = next(
        s for s in body["snapshots"] if s["date"] == "2024-07-04"
    )
    assert snapshot_with_missing_rainfall["rainfall_mm"] is None
    assert snapshot_with_missing_rainfall["data_quality_score"] == 0.5
    assert "rainfall_mm" not in snapshot_with_missing_rainfall["source_flags"]


def test_get_district_snapshots_404_for_unknown_district():
    response = client.get("/twin/MH/districts/NonexistentDistrict")
    assert response.status_code == 404
