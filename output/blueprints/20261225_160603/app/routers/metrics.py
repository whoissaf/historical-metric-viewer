"""Router API Historical Metric Viewer (backend).

Kontrak mengikuti Spec Bab 3 + PRD v1.0 Complete 6.1:
- GET    /api/v1/metrics
- POST   /api/v1/analyze
- POST   /api/v1/analyze/compare
- GET    /api/v1/analyze/{query_log_id}
- GET    /api/v1/health
"""
from __future__ import annotations

from datetime import date
from typing import Literal
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

from app.core.db import get_connection
from app.services.metric_service import (
    _AppError,
    analyze,
    compute_baseline_and_anomalies,
    compute_compare,
    get_analyze,
    get_allowlist,
    health,
)

router = APIRouter(prefix="/api/v1")


class AnomalyConfig(BaseModel):
    p95_threshold: float | None = Field(default=None, description="Custom p95 threshold")
    stddev_multiplier: float | None = Field(default=None, ge=0.1, le=10, description="Custom stddev multiplier")


class AnalyzeRequest(BaseModel):
    metric_name: str = Field(..., description="Nama metrik dari allowlist")
    time_range_start: date = Field(..., description="Tanggal mulai (YYYY-MM-DD)")
    time_range_end: date = Field(..., description="Tanggal akhir (YYYY-MM-DD)")
    granularity: Literal["day", "week"] = Field(default="day", description="Day atau week bucket")
    anomaly_config: AnomalyConfig | None = Field(default=None, description="Custom anomaly rules")


class CompareRequest(AnalyzeRequest):
    pass


def _config_dict(payload: AnalyzeRequest) -> dict | None:
    if payload.anomaly_config is None:
        return None
    return payload.anomaly_config.model_dump(exclude_none=True)


@router.get("/metrics")
def list_metrics():
    """GET /api/v1/metrics -> [{metric_name, description, unit, owner}]."""
    with get_connection() as conn:
        return get_allowlist(conn)


@router.post("/analyze")
def post_analyze(payload: AnalyzeRequest):
    """
    POST /api/v1/analyze -> {query_log_id, metric_name, granularity, time_range,
    freshness, buckets[], anomalies[], gaps[]}

    Error codes: 400 INVALID_METRIC | 400 INVALID_RANGE | 400 NO_DATA | 423 FRESHNESS_BLOCK | 500 INTERNAL
    """
    with get_connection() as conn:
        try:
            return analyze(
                payload.metric_name,
                payload.time_range_start,
                payload.time_range_end,
                conn,
                granularity=payload.granularity,
                anomaly_config=_config_dict(payload),
            )
        except _AppError as e:
            raise HTTPException(status_code=e.status_code, detail={"code": e.code, "message": e.message})


@router.post("/analyze/compare")
def post_analyze_compare(payload: CompareRequest):
    """POST /api/v1/analyze/compare -> {current, previous, delta}."""
    with get_connection() as conn:
        try:
            return compute_compare(
                payload.metric_name,
                payload.time_range_start,
                payload.time_range_end,
                conn,
                granularity=payload.granularity,
                anomaly_config=_config_dict(payload),
            )
        except _AppError as e:
            raise HTTPException(status_code=e.status_code, detail={"code": e.code, "message": e.message})


@router.get("/analyze/{query_log_id}")
def get_analyze_endpoint(query_log_id: int):
    """GET /api/v1/analyze/{id} -> idempotent read (sama dengan response POST)."""
    with get_connection() as conn:
        result = get_analyze(query_log_id, conn)
        if result is None:
            raise HTTPException(
                status_code=404, detail={"code": "NOT_FOUND", "message": "query_log_id tidak ditemukan"}
            )
        return result


@router.get("/health")
def health_endpoint():
    """GET /api/v1/health -> {rollup_ok, freshness_days, demo_schema_ok}."""
    with get_connection() as conn:
        return health(conn)


# --- Exposed for unit testing compute logic (no DB needed) ---
@router.get("/_test/compute")
def _test_compute():
    """Endpoint sementara untuk uji logika compute_baseline_and_anomalies tanpa DB."""
    sample = [
        {"bucket_start": "2026-01-01", "avg_value": 10.0},
        {"bucket_start": "2026-01-02", "avg_value": 12.0},
        {"bucket_start": "2026-01-03", "avg_value": 11.0},
        {"bucket_start": "2026-01-04", "avg_value": 50.0},  # anomaly
        {"bucket_start": "2026-01-05", "avg_value": 10.5},
    ]
    return compute_baseline_and_anomalies(sample)
