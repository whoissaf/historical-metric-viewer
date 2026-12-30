"""Endpoint test-only untuk seed deterministik & override Freshness (NODE_ENV=test)."""
from __future__ import annotations

import os
from datetime import date, timedelta

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from psycopg.rows import dict_row

from app.core.schema import METRIC_METADATA, ensure_schema
from app.core.test_state import is_test_mode, set_freshness_override

# Rollup sengaja read-only untuk role app (ADR-001); seed test memakai role admin.
TEST_ADMIN_DSN = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5432/metricview"
)

router = APIRouter(prefix="/api/v1/__test__")

DEFAULT_METRICS = ["cpu_usage", "mem_usage", "disk_io"]
DEFAULT_RANGE = {"start": "2025-09-01", "end": "2025-12-30"}
DEFAULT_ANOMALIES = {"cpu_usage": 3, "mem_usage": 2, "disk_io": 0}
DESCRIPTIONS = {k: v["description"] for k, v in METRIC_METADATA.items()}
ANOMALY_VALUES = {"cpu_usage": 95.0, "mem_usage": 95.0, "disk_io": 2380.0}


class SeedRequest(BaseModel):
    metrics: list[str] | None = None
    range: dict[str, str] | None = None
    freshness_days: int | None = None
    anomalies: dict[str, int] | None = None
    gap_days: list[str] | None = None
    anomaly_dates: list[str] | None = None


class FreshnessRequest(BaseModel):
    days: int = Field(ge=0)


def _guard() -> None:
    if not is_test_mode():
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Not found"})


def _base_value(metric: str, index: int) -> float:
    """Baseline konstan pada fixture agar rule p95 menghasilkan jumlah Anomaly tepat."""
    return {"cpu_usage": 62.0, "mem_usage": 68.0, "disk_io": 1650.0}.get(metric, 62.0)


@router.post("/seed")
def seed(payload: SeedRequest):
    _guard()
    metrics = payload.metrics or DEFAULT_METRICS
    start = date.fromisoformat((payload.range or DEFAULT_RANGE)["start"])
    end = date.fromisoformat((payload.range or DEFAULT_RANGE)["end"])
    anomalies_map = payload.anomalies or DEFAULT_ANOMALIES
    gap_days = set(payload.gap_days or [])
    anomaly_dates = set(payload.anomaly_dates or [])

    days = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)

    rows = []
    for metric in metrics:
        available = [d for d in days if d.isoformat() not in gap_days]
        if anomaly_dates:
            anomaly_set = {d for d in available if d.isoformat() in anomaly_dates}
        else:
            count = anomalies_map.get(metric, 0)
            count = max(0, min(count, len(available)))
            picked = {available[int((k + 1) * len(available) / (count + 1))] for k in range(count)}
            anomaly_set = picked

        anomaly_value = ANOMALY_VALUES.get(metric, 95.0)
        for index, day in enumerate(available):
            is_anomaly = day in anomaly_set
            avg = anomaly_value if is_anomaly else round(_base_value(metric, index), 2)
            p95 = round(avg + (0.0 if is_anomaly else 3.0), 2)
            mx = round(avg + (2.0 if is_anomaly else 6.0), 2)
            rows.append((metric, day, avg, p95, mx, 1440))

    ensure_schema(TEST_ADMIN_DSN)
    with psycopg.connect(TEST_ADMIN_DSN, autocommit=True, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            for metric, meta in METRIC_METADATA.items():
                cur.execute(
                    """
                    INSERT INTO demo.metric_allowlist (metric_name, description, unit, owner)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (metric_name) DO UPDATE SET
                        description = EXCLUDED.description,
                        unit = EXCLUDED.unit,
                        owner = EXCLUDED.owner
                    """,
                    (metric, meta["description"], meta["unit"], meta["owner"]),
                )
            cur.execute("DELETE FROM demo.annotation")
            cur.execute("DELETE FROM rollup.metrics_daily")
            cur.executemany(
                """
                INSERT INTO rollup.metrics_daily
                    (metric_name, bucket_start, avg_value, p95_value, max_value, sample_count)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                rows,
            )

    if payload.freshness_days is not None:
        set_freshness_override(payload.freshness_days)
    return {"ok": True, "metrics": metrics, "rows": len(rows), "freshness_days": payload.freshness_days}


@router.post("/freshness")
def set_freshness(payload: FreshnessRequest):
    _guard()
    set_freshness_override(payload.days)
    return {"ok": True, "freshness_days": payload.days}
