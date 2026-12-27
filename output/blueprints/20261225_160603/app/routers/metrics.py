"""Router API Historical Metric Viewer (backend).

Kontrak mengikuti Spec Bab 3 (root prd.txt + spec.txt):
- GET    /api/v1/metrics
- POST   /api/v1/analyze   (JSON body: {metric_name, time_range_start, time_range_end})
- GET    /api/v1/analyze/{query_log_id}
- GET    /api/v1/health
"""
from __future__ import annotations

from datetime import date
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

from app.core.db import get_connection
from app.services.metric_service import (
    _AppError,
    analyze,
    compute_baseline_and_anomalies,
    get_analyze,
    get_allowlist,
    health,
)

router = APIRouter(prefix="/api/v1")


class AnalyzeRequest(BaseModel):
    metric_name: str = Field(..., description="Nama metrik dari allowlist")
    time_range_start: date = Field(..., description="Tanggal mulai (YYYY-MM-DD)")
    time_range_end: date = Field(..., description="Tanggal akhir (YYYY-MM-DD)")


@router.get("/metrics")
def list_metrics():
    """GET /api/v1/metrics -> [{metric_name, description}] (allowlist)."""
    with get_connection() as conn:
        return get_allowlist(conn)


@router.post("/analyze")
def post_analyze(payload: AnalyzeRequest):
    """
    POST /api/v1/analyze -> {query_log_id, metric_name, time_range, freshness, buckets[], anomalies[], baseline}

    Error codes: 400 INVALID_METRIC | 400 INVALID_RANGE | 400 NO_DATA | 423 FRESHNESS_BLOCK | 500 INTERNAL
    """
    with get_connection() as conn:
        try:
            return analyze(
                payload.metric_name, payload.time_range_start, payload.time_range_end, conn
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
