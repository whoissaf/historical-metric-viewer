"""Koneksi database PostgreSQL untuk Historical Metric Viewer.

- rollup.* = read-only untuk app (data baca)
- demo.*   = writable (audit & result)

Semua query menggunakan parameter binding (tidak ada SQL bebas dari user).
"""
import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


def get_connection():
    """Buka koneksi ke PostgreSQL sebagai metricview_app (baca rollup, tulis demo)."""
    return psycopg.connect(settings.DATABASE_URL, autocommit=True, row_factory=dict_row)


def get_readonly_connection():
    """Koneksi read-only (role metricview_ro) untuk verifikasi batas read-only."""
    return psycopg.connect(settings.READ_REPLICA_URL or settings.DATABASE_URL, autocommit=True, row_factory=dict_row)
