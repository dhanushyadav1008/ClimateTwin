import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_root_returns_service_info():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "ClimateTwin API"
    assert body["status"] == "running"


def test_health_check_reports_db_connected():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["api"] == "healthy"
    assert body["database"] == "connected"
