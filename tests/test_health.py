"""
PRAVIX — Health Check Test

Verifies that the FastAPI scaffold and health check endpoint is running correctly.
"""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_check():
    """GET / should return 200 with project info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["project"] == "PRAVIX"
    assert "version" in data
