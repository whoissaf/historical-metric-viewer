"""State test-only untuk endpoint __test__ (aktif hanya saat NODE_ENV=test)."""
from __future__ import annotations

import os

_freshness_override: int | None = None


def is_test_mode() -> bool:
    return os.environ.get("NODE_ENV") == "test"


def get_freshness_override() -> int | None:
    return _freshness_override


def set_freshness_override(days: int | None) -> None:
    global _freshness_override
    _freshness_override = days
