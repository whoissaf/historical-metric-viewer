"""Historical Metric Viewer — FastAPI backend (per prd.txt + spec.txt root)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.db import get_connection
from app.core.schema import ensure_schema, verify_readonly_role
from app.routers import annotations, metrics
from app.core.test_state import is_test_mode
from app.services.metric_service import _AppError


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Migrasi schema demo.* idempoten + verifikasi koneksi & batas read-only saat startup
    ensure_schema()
    with get_connection() as conn:
        conn.cursor().execute("SELECT 1")
        verify_readonly_role(conn)
    yield


app = FastAPI(
    title="Historical Metric Viewer",
    version="1.0.0",
    lifespan=lifespan,
    description="Viewer metrik historis >90 hari, rollup read-only, anomali rule-based.",
)


@app.exception_handler(_AppError)
async def app_error_handler(request: Request, exc: _AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": {"code": exc.code, "message": exc.message}},
    )


app.include_router(metrics.router)
app.include_router(annotations.router)
if is_test_mode():
    from app.routers import test_seed
    app.include_router(test_seed.router)


@app.get("/")
def root():
    return {
        "name": "Historical Metric Viewer",
        "version": "1.0.0",
        "dataset": settings.DATASET_LABEL,
        "docs": "/docs",
    }
