"""Production readiness tests (PRD 11.3 + Sprint 2 startup guard)."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import os
import time

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.core.test_state import set_freshness_override

client = TestClient(main_module.app)
TODAY = date(2025, 12, 30)
START_90 = TODAY - timedelta(days=89)


@pytest.fixture(autouse=True)
def _freshness():
    set_freshness_override(0)
    yield
    set_freshness_override(None)


def test_startup_fails_if_role_too_broad(monkeypatch):
    """ADR-001: startup harus gagal bila role app punya INSERT di rollup.*."""

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, params=None):
            self.query = query

        def fetchone(self):
            return {"can_insert": True}

    class FakeConn:
        def cursor(self):
            return FakeCursor()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(main_module, "ensure_schema", lambda: None)
    monkeypatch.setattr(main_module, "get_connection", FakeConn)

    async def enter_lifespan():
        async with main_module.lifespan(main_module.app):
            pass

    with pytest.raises(RuntimeError, match="ADR-001"):
        asyncio.run(enter_lifespan())


def test_timezone_asia_jakarta():
    """Bucket date tidak bergeser meski TZ lokal = Asia/Jakarta (UTC+7)."""
    original_tz = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "Asia/Jakarta"
        if hasattr(time, "tzset"):
            time.tzset()
        r = client.post("/api/v1/analyze", json={
            "metric_name": "cpu_usage",
            "time_range_start": str(START_90),
            "time_range_end": str(TODAY),
        })
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["buckets"][0]["bucket_start"] == str(START_90)
        assert body["buckets"][-1]["bucket_start"] == str(TODAY)
        assert body["time_range"]["days"] == 90
    finally:
        if original_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = original_tz
        if hasattr(time, "tzset"):
            time.tzset()


def test_concurrent_analyze_same_metric():
    """Beberapa analyze paralel untuk metrik yang sama tetap konsisten & menghasilkan id unik."""

    def run_once(_):
        return client.post("/api/v1/analyze", json={
            "metric_name": "cpu_usage",
            "time_range_start": str(START_90),
            "time_range_end": str(TODAY),
        })

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(run_once, range(4)))

    assert all(r.status_code == 200 for r in responses), [r.text for r in responses]
    ids = [r.json()["query_log_id"] for r in responses]
    assert len(set(ids)) == 4
    assert all(len(r.json()["buckets"]) == 90 for r in responses)


def test_analyze_with_existing_query_log_id():
    """GET /api/v1/analyze/{id} berulang kali mengembalikan hasil yang identik."""
    post = client.post("/api/v1/analyze", json={
        "metric_name": "mem_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
        "granularity": "week",
    })
    assert post.status_code == 200, post.text
    qid = post.json()["query_log_id"]
    first = client.get(f"/api/v1/analyze/{qid}")
    second = client.get(f"/api/v1/analyze/{qid}")
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert first.json()["granularity"] == "week"
