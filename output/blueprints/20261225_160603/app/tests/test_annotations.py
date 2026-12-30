"""Integration tests Annotation CRUD (PRD 2.7 / 11.1)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.db import get_connection

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clean_annotations():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM demo.annotation")
    yield
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM demo.annotation")


def test_annotation_create_list_delete():
    created = client.post("/api/v1/annotations", json={
        "metric_name": "cpu_usage",
        "bucket_start": "2025-11-15",
        "note": "deploy v1.2",
    })
    assert created.status_code == 200, created.text
    row = created.json()
    assert row["id"] > 0
    assert row["metric_name"] == "cpu_usage"
    assert row["bucket_start"] == "2025-11-15"
    assert row["note"] == "deploy v1.2"

    listed = client.get("/api/v1/annotations", params={
        "metric_name": "cpu_usage", "start": "2025-11-01", "end": "2025-11-30",
    })
    assert listed.status_code == 200
    assert [r["id"] for r in listed.json()] == [row["id"]]

    # Range filter mengecualikan annotation di luar rentang
    outside = client.get("/api/v1/annotations", params={
        "metric_name": "cpu_usage", "start": "2025-12-01", "end": "2025-12-30",
    })
    assert outside.json() == []

    deleted = client.delete(f"/api/v1/annotations/{row['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True
    assert client.get("/api/v1/annotations", params={"metric_name": "cpu_usage"}).json() == []


def test_annotation_duplicate_is_idempotent():
    payload = {"metric_name": "mem_usage", "bucket_start": "2025-10-10", "note": "restart node"}
    first = client.post("/api/v1/annotations", json=payload)
    second = client.post("/api/v1/annotations", json=payload)
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]


def test_annotation_invalid_metric_and_missing_delete():
    bad = client.post("/api/v1/annotations", json={
        "metric_name": "not_allowed", "bucket_start": "2025-10-10", "note": "x",
    })
    assert bad.status_code == 400
    assert bad.json()["detail"]["code"] == "INVALID_METRIC"

    missing = client.delete("/api/v1/annotations/999999")
    assert missing.status_code == 404
    assert missing.json()["detail"]["code"] == "NOT_FOUND"
