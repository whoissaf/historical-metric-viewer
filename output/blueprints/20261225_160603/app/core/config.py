"""Konfigurasi aplikasi Historical Metric Viewer (backend).

Sumber .env di root projek. Default cocok untuk demo lokal
dengan cluster PostgreSQL yang dijalankan agent di /tmp/opencode.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Database (PostgreSQL) ---
    DATABASE_URL: str = "postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview?host=/tmp/opencode"
    DATABASE_ADMIN_URL: str = "postgresql://postgres:postgres@127.0.0.1:5432/metricview"  # DDL migrasi & seed test hanya
    READ_REPLICA_URL: str | None = None  # rollup.* dibaca via DATABASE_URL (read-only role dipakai untuk verifikasi)
    STATEMENT_TIMEOUT_MS: int = 10000   # timeout POST /analyze = 10 detik (Spec Bab 3)
    ROW_LIMIT: int = 5000

    # --- Auth / API key (demo lokal, ADR-010) ---
    API_KEYS: str = "qp-sre-demo-key:sre,qp-dba-demo-key:dba"  # "key:role,key:role"
    RATE_LIMIT_PER_MINUTE: int = 60
    MAX_CONCURRENT_ANALYSES: int = 20

    # --- Gemini (opsional, P2 / ADR-004) ---
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_TIMEOUT_SECONDS: float = 4.5
    GEMINI_ENABLED: bool = False  # feature flag default OFF (PRD D4)

    # --- Dataset / freshness (PRD) ---
    DATASET_LABEL: str = "sample_dataset"
    FRESHNESS_WARNING_DAYS: int = 7   # >7 hari warning
    FRESHNESS_BLOCK_DAYS: int = 30    # >30 hari blokir

    # --- Range constraints (Spec) ---
    MIN_RANGE_DAYS: int = 90
    MAX_RANGE_DAYS: int = 365


settings = Settings()
