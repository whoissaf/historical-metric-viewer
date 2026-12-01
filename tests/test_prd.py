import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_prd_route_exists():
    # Just verify the route is registered (not 404)
    response = client.post("/api/v1/prd/generate", json={})
    # Should be 422 (validation error) not 404
    assert response.status_code == 422