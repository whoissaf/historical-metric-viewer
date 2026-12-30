"""Koneksi database PostgreSQL untuk Historical Metric Viewer.

- rollup.* = read-only untuk app (data baca)
- demo.*   = writable (audit & result)

Semua query menggunakan parameter binding (tidak ada SQL bebas dari user).
Koneksi dikelola via psycopg_pool (lazy, thread-safe) untuk menghindari
connection churn pada beban paralel (H3 — lihat analisis L3).
"""
import threading

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import settings

_pools: dict[str, ConnectionPool] = {}
_pools_lock = threading.Lock()


class _PooledConnection:
    """Context manager yang meminjamkan koneksi dari pool dan mengembalikannya.

    Tidak memanggil Connection.__exit__ (yang menutup koneksi), karena koneksi
    harus tetap hidup di pool. Autocommit=True jadi tidak ada transaksi menggantung.
    """

    def __init__(self, pool: ConnectionPool, conn: psycopg.Connection):
        self._pool = pool
        self._conn = conn

    def __enter__(self) -> psycopg.Connection:
        return self._conn

    def __exit__(self, exc_type, exc, tb) -> None:
        self._pool.putconn(self._conn)

    def __getattr__(self, name):
        return getattr(self._conn, name)


def _get_pool(dsn: str) -> ConnectionPool:
    pool = _pools.get(dsn)
    if pool is None:
        with _pools_lock:
            pool = _pools.get(dsn)
            if pool is None:
                pool = ConnectionPool(
                    dsn,
                    min_size=2,
                    max_size=20,
                    timeout=30,
                    kwargs={"autocommit": True, "row_factory": dict_row},
                    open=True,
                )
                _pools[dsn] = pool
    return pool


def get_connection():
    """Pinjam koneksi ke PostgreSQL sebagai metricview_app (baca rollup, tulis demo)."""
    pool = _get_pool(settings.DATABASE_URL)
    return _PooledConnection(pool, pool.getconn())


def get_readonly_connection():
    """Koneksi read-only (role metricview_ro) untuk verifikasi batas read-only."""
    dsn = settings.READ_REPLICA_URL or settings.DATABASE_URL
    pool = _get_pool(dsn)
    return _PooledConnection(pool, pool.getconn())
