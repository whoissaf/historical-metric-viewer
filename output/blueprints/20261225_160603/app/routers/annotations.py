"""Router Annotations v1.0 (PRD 2.7 / 6.1).

- POST   /api/v1/annotations
- GET    /api/v1/annotations?metric_name=X&start=Y&end=Z
- DELETE /api/v1/annotations/{id}
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from psycopg.errors import UniqueViolation

from app.core.db import get_connection
from app.services.metric_service import INVALID_METRIC, _AppError

router = APIRouter(prefix="/api/v1/annotations")


class AnnotationCreate(BaseModel):
    metric_name: str = Field(..., min_length=1)
    bucket_start: date
    note: str = Field(..., min_length=1, max_length=500)


def _row_to_dict(row: dict) -> dict:
    return {
        "id": row["id"],
        "metric_name": row["metric_name"],
        "bucket_start": str(row["bucket_start"]),
        "note": row["note"],
        "created_at": str(row["created_at"]),
    }


@router.post("")
def create_annotation(payload: AnnotationCreate):
    """Tambah annotation. Idempoten untuk kombinasi (metric_name, bucket_start, note)."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM demo.metric_allowlist WHERE metric_name = %s",
                (payload.metric_name,),
            )
            if not cur.fetchone():
                raise _AppError(400, INVALID_METRIC, f"Metrik '{payload.metric_name}' tidak ada di allowlist")
            try:
                cur.execute(
                    """
                    INSERT INTO demo.annotation (metric_name, bucket_start, note)
                    VALUES (%s, %s, %s)
                    RETURNING id, metric_name, bucket_start, note, created_at
                    """,
                    (payload.metric_name, payload.bucket_start, payload.note.strip()),
                )
                return _row_to_dict(cur.fetchone())
            except UniqueViolation:
                cur.execute(
                    """
                    SELECT id, metric_name, bucket_start, note, created_at
                    FROM demo.annotation
                    WHERE metric_name = %s AND bucket_start = %s AND note = %s
                    ORDER BY id LIMIT 1
                    """,
                    (payload.metric_name, payload.bucket_start, payload.note.strip()),
                )
                return _row_to_dict(cur.fetchone())


@router.get("")
def list_annotations(
    metric_name: str = Query(..., min_length=1),
    start: date | None = None,
    end: date | None = None,
):
    """Daftar annotation untuk satu metrik pada rentang opsional."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, metric_name, bucket_start, note, created_at
                FROM demo.annotation
                WHERE metric_name = %s
                  AND (%s::date IS NULL OR bucket_start >= %s)
                  AND (%s::date IS NULL OR bucket_start <= %s)
                ORDER BY bucket_start, id
                """,
                (metric_name, start, start, end, end),
            )
            return [_row_to_dict(row) for row in cur.fetchall()]


@router.delete("/{annotation_id}")
def delete_annotation(annotation_id: int):
    """Hapus annotation berdasarkan id; 404 NOT_FOUND bila tidak ada."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM demo.annotation WHERE id = %s RETURNING id",
                (annotation_id,),
            )
            if not cur.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail={"code": "NOT_FOUND", "message": "Annotation tidak ditemukan"},
                )
    return {"ok": True, "id": annotation_id}
