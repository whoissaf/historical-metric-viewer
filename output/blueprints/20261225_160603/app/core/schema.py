"""Migrasi idempoten untuk schema demo.* (v1.0 Complete).

DDL tidak boleh dijalankan oleh role app (metricview_app tidak punya hak CREATE
di schema demo, ADR-001). Migrasi memakai role admin lewat DATABASE_ADMIN_URL.

Perubahan v1.0:
- demo.metric_allowlist: tambah kolom unit, owner (PRD 2.5 / 7.2)
- demo.annotation: tabel catatan investigasi + index (PRD 2.7 / 7.2)
- demo.query_log: tambah kolom granularity, anomaly_config agar GET /analyze/{id}
  idempoten terhadap opsi yang dipakai saat POST (PRD 2.8 / 2.10)
"""
from __future__ import annotations

import json

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings

METRIC_METADATA = {
    "cpu_usage": {"unit": "%", "owner": "platform", "description": "CPU usage average"},
    "mem_usage": {"unit": "%", "owner": "platform", "description": "Memory usage average"},
    "disk_io": {"unit": "MB/s", "owner": "storage", "description": "Disk I/O throughput"},
}

DDL_STATEMENTS = (
    "ALTER TABLE demo.metric_allowlist ADD COLUMN IF NOT EXISTS unit text",
    "ALTER TABLE demo.metric_allowlist ADD COLUMN IF NOT EXISTS owner text",
    """
    CREATE TABLE IF NOT EXISTS demo.annotation (
        id bigserial PRIMARY KEY,
        metric_name text NOT NULL,
        bucket_start date NOT NULL,
        note text NOT NULL,
        created_at timestamptz DEFAULT now(),
        UNIQUE(metric_name, bucket_start, note)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_annotation_metric_range
        ON demo.annotation(metric_name, bucket_start)
    """,
    "ALTER TABLE demo.query_log ADD COLUMN IF NOT EXISTS granularity text NOT NULL DEFAULT 'day'",
    "ALTER TABLE demo.query_log ADD COLUMN IF NOT EXISTS anomaly_config jsonb",
    """
    DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'metricview_app') THEN
            GRANT SELECT, INSERT, DELETE, UPDATE ON demo.annotation TO metricview_app;
            GRANT USAGE, SELECT ON SEQUENCE demo.annotation_id_seq TO metricview_app;
        END IF;
    END $$;
    """,
)


def ensure_schema(admin_dsn: str | None = None) -> None:
    """Jalankan DDL idempoten + isi metadata allowlist bila belum ada."""
    dsn = admin_dsn or settings.DATABASE_ADMIN_URL
    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            for statement in DDL_STATEMENTS:
                cur.execute(statement)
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
            # Backfill metadata untuk metrik yang sudah ada sebelum migrasi.
            for metric, meta in METRIC_METADATA.items():
                cur.execute(
                    """
                    UPDATE demo.metric_allowlist SET
                        description = COALESCE(description, %s),
                        unit = COALESCE(unit, %s),
                        owner = COALESCE(owner, %s)
                    WHERE metric_name = %s
                    """,
                    (meta["description"], meta["unit"], meta["owner"], metric),
                )


def verify_readonly_role(conn) -> None:
    """Startup guard (ADR-001): role app TIDAK boleh menulis ke rollup.*.

    Dua lapis read-only: privilege DB + guard startup ini. Bila role terlalu
    luas, aplikasi gagal start daripada diam-diam melanggar ADR-001.
    """
    with conn.cursor() as cur:
        cur.execute(
            "SELECT has_table_privilege(current_user, 'rollup.metrics_daily', 'INSERT') AS can_insert"
        )
        row = cur.fetchone()
    if row and row["can_insert"]:
        raise RuntimeError(
            "Startup ditolak: role app memiliki hak INSERT pada rollup.metrics_daily (ADR-001)"
        )


def serialize_anomaly_config(config: dict | None) -> str | None:
    return json.dumps(config, sort_keys=True) if config else None
