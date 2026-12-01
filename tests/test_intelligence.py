import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from app.main import app
from app.db.models import PainPointDB

client = TestClient(app)

def test_insights_endpoint_requires_params():
    response = client.get("/api/v1/intelligence/insights")
    assert response.status_code == 422  # Missing required params

def test_pattern_detection_requires_auth():
    response = client.post("/api/v1/admin/intelligence/detect-patterns", json={})
    assert response.status_code == 401

def test_pattern_detection_with_invalid_auth():
    response = client.post(
        "/api/v1/admin/intelligence/detect-patterns",
        json={},
        headers={"X-Admin-Key": "wrong"}
    )
    assert response.status_code == 401