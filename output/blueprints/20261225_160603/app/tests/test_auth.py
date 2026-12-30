"""Tests API key auth middleware + version field (revisi.txt v1.1).

3 tes baru untuk mendukung klaim v1.1 non-breaking:
- version field di /api/v1/health (additive)
- HMVIEWER_API_KEY kosong → no auth (backward compatible)
- HMVIEWER_API_KEY di-set → semua /api/* butuh Bearer token
"""
import os
from datetime import date, timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

TODAY = date(2025, 12, 30)
START_90 = TODAY - timedelta(days=89)


@pytest.fixture(autouse=True)
def restore_settings_after_each_test():
    """Reload config/auth setelah tiap test agar HMVIEWER_API_KEY tidak bocor ke test lain."""
    original_env = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(original_env)
    from app.core.test_state import set_freshness_override
    set_freshness_override(None)
    from importlib import reload
    import app.core.config as config_mod
    import app.middleware.auth as auth_mod
    reload(config_mod)
    reload(auth_mod)


# --- Test 1: version field di /api/v1/health (additive, non-breaking) ---

def test_health_includes_version_field():
    """Health endpoint harus mengembalikan field 'version' (v1.1 tambahan)."""
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["rollup_ok"] is True
    assert body["demo_schema_ok"] is True
    assert isinstance(body["freshness_days"], int) and body["freshness_days"] >= 0
    assert "version" in body, "version field harus ada di response health (v1.1)"
    assert body["version"] == "1.0.0"


# --- Test 2: HMVIEWER_API_KEY kosong → no auth (backward compatible) ---

def test_no_api_key_env_means_no_auth():
    """Jika HMVIEWER_API_KEY kosong (tidak di-set), semua endpoint accessible tanpa header."""
    with patch.dict(os.environ, {"HMVIEWER_API_KEY": ""}, clear=False):
        # Reload settings agar middleware baca env baru
        from importlib import reload
        import app.core.config as config_mod
        reload(config_mod)
        import app.middleware.auth as auth_mod
        reload(auth_mod)

        from app.core.test_state import set_freshness_override
        set_freshness_override(0)
        client = TestClient(app)
        r = client.get("/api/v1/health")
        assert r.status_code == 200, "Tanpa HMVIEWER_API_KEY, health harus 200 (no auth)"
        r = client.get("/api/v1/metrics")
        assert r.status_code == 200, "Tanpa HMVIEWER_API_KEY, metrics harus 200 (no auth)"
        r = client.post("/api/v1/analyze", json={
            "metric_name": "cpu_usage",
            "time_range_start": str(START_90),
            "time_range_end": str(TODAY),
        })
        assert r.status_code in (200, 400), "Analyze tanpa auth key harus diizinkan (tanpa DB block)"  # noqa: E501


# --- Test 3: HMVIEWER_API_KEY di-set → 401 tanpa Bearer, 200 dengan Bearer ---

def test_api_key_middleware_401_without_bearer():
    """Jika HMVIEWER_API_KEY di-set, request tanpa Authorization harus 401."""
    with patch.dict(os.environ, {"HMVIEWER_API_KEY": "test-secret-key"}, clear=False):
        from importlib import reload
        import app.core.config as config_mod
        reload(config_mod)
        import app.middleware.auth as auth_mod
        reload(auth_mod)

        client = TestClient(app)
        r = client.get("/api/v1/health")
        assert r.status_code == 401, "Dengan HMVIEWER_API_KEY, tanpa Bearer harus 401"
        assert r.json()["code"] == "UNAUTHORIZED"


def test_api_key_middleware_200_with_correct_bearer():
    """Jika HMVIEWER_API_KEY di-set, request dengan Bearer yang benar harus 200."""
    with patch.dict(os.environ, {"HMVIEWER_API_KEY": "test-secret-key"}, clear=False):
        from importlib import reload
        import app.core.config as config_mod
        reload(config_mod)
        import app.middleware.auth as auth_mod
        reload(auth_mod)

        client = TestClient(app)
        headers = {"Authorization": "Bearer test-secret-key"}
        r = client.get("/api/v1/health", headers=headers)
        assert r.status_code == 200, "Dengan Bearer yang benar, health harus 200"
        r = client.get("/api/v1/metrics", headers=headers)
        assert r.status_code == 200, "Dengan Bearer yang benar, metrics harus 200"


def test_api_key_middleware_401_with_wrong_bearer():
    """Jika HMVIEWER_API_KEY di-set, request dengan Bearer yang salah harus 401."""
    with patch.dict(os.environ, {"HMVIEWER_API_KEY": "test-secret-key"}, clear=False):
        from importlib import reload
        import app.core.config as config_mod
        reload(config_mod)
        import app.middleware.auth as auth_mod
        reload(auth_mod)

        client = TestClient(app)
        headers = {"Authorization": "Bearer wrong-key"}
        r = client.get("/api/v1/health", headers=headers)
        assert r.status_code == 401, "Dengan Bearer salah harus 401"
