"""Integration tests API menggunakan TestClient + DB nyata."""
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.test_state import set_freshness_override

client = TestClient(app)

# Tanggal mengikuti jangkauan data seed rollup (2025-09-01 s.d 2025-12-30),
# bukan tanggal kalender saat ini — agar test deterministik dan tidak NO_DATA.
TODAY = date(2025, 12, 30)
START_90 = TODAY - timedelta(days=89)   # 90 hari = 2025-10-02


@pytest.fixture(autouse=True)
def _reset_freshness_override():
    """Data seed berusia >30 hari relatif terhadap today; override 0 agar
    endpoint /analyze tidak terblokir 423 FRESHNESS_BLOCK saat integration test."""
    set_freshness_override(0)
    yield
    set_freshness_override(None)


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["rollup_ok"] is True
    assert body["demo_schema_ok"] is True
    assert body["freshness_days"] == 0


def test_metrics_allowlist():
    r = client.get("/api/v1/metrics")
    assert r.status_code == 200
    names = [m["metric_name"] for m in r.json()]
    assert names == ["cpu_usage", "disk_io", "mem_usage"]


def test_analyze_happy_path():
    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["query_log_id"] is not None
    assert body["metric_name"] == "cpu_usage"
    assert body["time_range"]["days"] == 90
    assert body["freshness"]["status"] == "ok"
    assert body["baseline"]["median"] is not None
    assert body["baseline"]["p95"] is not None
    assert body["baseline"]["stddev"] is not None
    assert len(body["buckets"]) == 90
    # anomali terdeteksi (seed memuat spike)
    assert len(body["anomalies"]) >= 1
    # tiap anomaly punya rule yang valid
    for a in body["anomalies"]:
        assert a["rule"] in ("p95_exceeded", "stddev_2x")


def test_analyze_invalid_metric():
    r = client.post("/api/v1/analyze", json={
        "metric_name": "nonexistent",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_METRIC"


def test_analyze_range_too_short():
    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(TODAY - timedelta(days=10)),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_RANGE"


def test_analyze_range_too_long():
    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(TODAY - timedelta(days=400)),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_RANGE"


def test_analyze_start_after_end():
    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(TODAY),
        "time_range_end": str(START_90),
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_RANGE"


def test_analyze_get_idempotent():
    post = client.post("/api/v1/analyze", json={
        "metric_name": "mem_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert post.status_code == 200
    qid = post.json()["query_log_id"]

    get = client.get(f"/api/v1/analyze/{qid}")
    assert get.status_code == 200
    body = get.json()
    assert body["query_log_id"] == qid
    assert body["metric_name"] == "mem_usage"
    assert len(body["buckets"]) == 90


def test_analyze_get_not_found():
    r = client.get("/api/v1/analyze/999999")
    assert r.status_code == 404


def test_analyze_detects_gaps():
    """Gap (tanggal hilang di rollup) tetap muncul di chart dengan is_gap=True
    dan dicatat di daftar gaps, tapi tidak dihitung ke baseline."""
    import psycopg
    from psycopg.rows import dict_row

    # Setup gap butuh superuser (rollup read-only untuk metricview_app)
    # DSN TCP dengan password (konsisten dengan test lain; bukan Unix socket peer auth)
    admin_dsn = "postgresql://postgres:postgres@127.0.0.1:5432/metricview"
    removed = None
    admin = psycopg.connect(admin_dsn, autocommit=True, row_factory=dict_row)
    try:
        try:
            with admin.cursor() as cur:
                cur.execute("SELECT * FROM rollup.metrics_daily WHERE metric_name='cpu_usage' "
                            "AND bucket_start BETWEEN '2025-10-15' AND '2025-10-20' ORDER BY bucket_start")
                removed = cur.fetchall()
                cur.execute("DELETE FROM rollup.metrics_daily WHERE metric_name='cpu_usage' "
                            "AND bucket_start BETWEEN '2025-10-15' AND '2025-10-20'")
        finally:
            admin.close()

        r = client.post("/api/v1/analyze", json={
            "metric_name": "cpu_usage",
            "time_range_start": str(START_90),
            "time_range_end": str(TODAY),
        })
        assert r.status_code == 200, r.text
        body = r.json()
        assert len(body["buckets"]) == 90
        assert len(body["gaps"]) == 6
        assert all(b["is_gap"] for b in body["buckets"]
                   if b["bucket_start"] in body["gaps"])
    finally:
        # Restore SELALU dijalankan, bahkan jika assert gagal — mencegah
        # kegagalan berantai (cascading failure) pada test berikutnya.
        admin = psycopg.connect(admin_dsn, autocommit=True, row_factory=dict_row)
        try:
            with admin.cursor() as cur:
                if removed:
                    for row in removed:
                        cur.execute("""INSERT INTO rollup.metrics_daily
                            (metric_name, bucket_start, avg_value, p95_value, max_value, sample_count)
                            VALUES (%s,%s,%s,%s,%s,%s)
                            ON CONFLICT (metric_name, bucket_start) DO UPDATE SET
                              avg_value=EXCLUDED.avg_value,
                              p95_value=EXCLUDED.p95_value,
                              max_value=EXCLUDED.max_value,
                              sample_count=EXCLUDED.sample_count""",
                            (row["metric_name"], row["bucket_start"], row["avg_value"],
                             row["p95_value"], row["max_value"], row["sample_count"]))
        finally:
            admin.close()


def test_analyze_baseline_deterministik():
    """Baseline median/p95/stddev harus sama dengan perhitungan manual dari rollup."""
    import psycopg, statistics, math
    from psycopg.rows import dict_row

    conn = psycopg.connect("postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview",
                           autocommit=True, row_factory=dict_row)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT avg_value FROM rollup.metrics_daily WHERE metric_name='cpu_usage' "
                        "AND bucket_start BETWEEN %s AND %s ORDER BY bucket_start",
                        (str(START_90), str(TODAY)))
            vals = [float(r["avg_value"]) for r in cur.fetchall()]

        r = client.post("/api/v1/analyze", json={
            "metric_name": "cpu_usage",
            "time_range_start": str(START_90),
            "time_range_end": str(TODAY),
        })
        assert r.status_code == 200
        body = r.json()

        sorted_v = sorted(vals)
        k = (len(sorted_v) - 1) * 0.95
        f = math.floor(k); c = math.ceil(k)
        manual_p95 = float(sorted_v[int(k)]) if f == c else float(
            sorted_v[int(f)] * (c - k) + sorted_v[int(c)] * (k - f))
        manual_median = statistics.median(vals)
        manual_mean = statistics.mean(vals)
        manual_std = math.sqrt(sum((v - manual_mean) ** 2 for v in vals) / len(vals))

        assert abs(body["baseline"]["median"] - manual_median) < 0.01
        assert abs(body["baseline"]["p95"] - manual_p95) < 0.01
        assert abs(body["baseline"]["stddev"] - manual_std) < 0.01
    finally:
        conn.close()


def test_readonly_role_cannot_write_rollup():
    """Role metricview_app (baca rollup, tulis demo) TIDAK boleh INSERT ke rollup.metrics_daily.
    
    Spec A12: app benar-benar read-only untuk rollup, bukan sekadar klaim dokumentasi.
    """
    import psycopg
    from psycopg.rows import dict_row

    conn = psycopg.connect("postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview",
                           autocommit=True, row_factory=dict_row)
    try:
        with conn.cursor() as cur:
            try:
                cur.execute("""
                    INSERT INTO rollup.metrics_daily
                        (metric_name, bucket_start, avg_value, p95_value, max_value, sample_count)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, ("cpu_usage", "2026-01-01", 50.0, 55.0, 60.0, 1))
                # Jika tidak ada exception, tes gagal — seharusnya ditolak
                assert False, "EXPECTED: INSERT ke rollup.metrics_daily harus ditolak (permission denied)"
            except psycopg.errors.InsufficientPrivilege:
                # Ditetapkan: role tidak punya hak INSERT pada rollup.*
                pass
    finally:
        conn.close()


def test_query_log_written_on_analyze():
    """Setelah POST /analyze sukses, ada row baru di demo.query_log dengan status='success'.
    
    Tidak cukup hanya assert query_log_id != null; harus memverifikasi write DB sebenarnya.
    """
    import psycopg
    from psycopg.rows import dict_row

    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 200, r.text
    body = r.json()
    qid = body["query_log_id"]

    conn = psycopg.connect("postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview",
                           autocommit=True, row_factory=dict_row)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM demo.query_log WHERE id = %s", (qid,))
            row = cur.fetchone()
            assert row is not None, f"query_log id={qid} tidak ditemukan di DB"
            assert row["status"] == "success"
            assert row["metric_name"] == "cpu_usage"
            assert str(row["time_range_start"]) == str(START_90)
            assert str(row["time_range_end"]) == str(TODAY)
    finally:
        conn.close()


def test_anomaly_results_written():
    """Setelah POST /analyze sukses, ada row di demo.anomaly_result untuk setiap anomali.
    
    Setiap anomali yang dikembalikan API harus memiliki baris corrispondensi di DB.
    """
    import psycopg
    from psycopg.rows import dict_row

    r = client.post("/api/v1/analyze", json={
        "metric_name": "cpu_usage",
        "time_range_start": str(START_90),
        "time_range_end": str(TODAY),
    })
    assert r.status_code == 200, r.text
    body = r.json()
    qid = body["query_log_id"]
    anomalies = body["anomalies"]

    conn = psycopg.connect("postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview",
                           autocommit=True, row_factory=dict_row)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM demo.anomaly_result WHERE query_log_id = %s ORDER BY bucket_start", (qid,))
            rows = cur.fetchall()
            assert len(rows) == len(anomalies), f"expect {len(anomalies)} anomaly_result, dapat {len(rows)}"
            for row in rows:
                assert row["rule"] in ("p95_exceeded", "stddev_2x")
                assert row["query_log_id"] == qid
    finally:
        conn.close()
