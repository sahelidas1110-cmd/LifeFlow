from fastapi.testclient import TestClient

from lifeflow.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_root_endpoint():
    """Verify the root endpoint response."""

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Welcome to LifeFlow API.",
        "data": {
            "status": "running",
            "application": "LifeFlow",
        },
    }


def test_health_endpoint():
    """Verify the API health endpoint response."""

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Application health checked successfully.",
        "data": {
            "status": "healthy",
            "application": "LifeFlow",
        },
    }
