"""Integration tests POST /api/v1/analyze/compare (PRD 2.4 / 11.1)."""
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.test_state import set_freshness_override

client = TestClient(app)
TODAY = date(2025, 12, 30)
START_90 = TODAY - timedelta(days=89)


@pytest.fixture(autouse=True)
def _freshness():
    set_freshness_override(0)
    yield
    set_freshness_override(None)


def test_compare_returns_current_previous_and_delta():
    r = client.post("/api/v1/analyze/compare", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"current", "previous", "delta"}
    assert body["current"]["query_log_id"] != body["previous"]["query_log_id"]
    assert body["previous"]["time_range"]["end"] == str(START_90 - timedelta(days=1))
    assert body["previous"]["time_range"]["days"] == body["current"]["time_range"]["days"] == 90
    assert len(body["previous"]["buckets"]) == 90
    assert "median_pct" in body["delta"]
    assert "p95_pct" in body["delta"]
    assert isinstance(body["delta"]["anomaly_count"], int)


def test_compare_delta_matches_manual_calculation():
    r = client.post("/api/v1/analyze/compare", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 200, r.text
    body = r.json()
    cur = body["current"]["baseline"]
    prev = body["previous"]["baseline"]
    assert body["delta"]["median_pct"] == round((cur["median"] - prev["median"]) / prev["median"] * 100, 2)
    assert body["delta"]["p95_pct"] == round((cur["p95"] - prev["p95"]) / prev["p95"] * 100, 2)
    assert body["delta"]["anomaly_count"] == (
        len(body["current"]["anomalies"]) - len(body["previous"]["anomalies"])
    )


def test_compare_invalid_metric():
    r = client.post("/api/v1/analyze/compare", json={
        "metric_name": "unknown_metric",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_METRIC"


def test_compare_invalid_range():
    r = client.post("/api/v1/analyze/compare", json={
        "metric_name": "cpu_usage",
        "time_range_start": "2025-12-01",
        "time_range_end": "2025-12-30",
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_RANGE"
