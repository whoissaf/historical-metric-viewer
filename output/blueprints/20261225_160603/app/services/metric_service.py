"""
Layanan inti Historical Metric Viewer (backend).

Kontrak API mengikuti Spec Bab 3 (root prd.txt + spec.txt):
- GET /api/v1/metrics        -> allowlist
- POST /api/v1/analyze       -> validasi + query rollup + baseline/anomali + tulis audit
- GET /api/v1/analyze/{id}   -> idempotent read
- GET /api/v1/health         -> rollup_ok, freshness_days, demo_schema_ok

Semua angka di UI berasal dari DB (demo.query_log / demo.anomaly_result), bukan estimasi.
"""
from __future__ import annotations

import math
import statistics
from datetime import date, datetime, timedelta, timezone
from statistics import median

from app.core.config import settings
from app.core.db import get_connection
from app.core.test_state import get_freshness_override

# --- Error codes (Spec Bab 3) ---
INVALID_METRIC = "INVALID_METRIC"
INVALID_RANGE = "INVALID_RANGE"
NO_DATA = "NO_DATA"
FRESHNESS_BLOCK = "FRESHNESS_BLOCK"

STATUS_SUCCESS = "success"
STATUS_BLOCKED = "blocked"
STATUS_FAILED = "failed"


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _expand_buckets(rows: list[dict], time_range_start: date, time_range_end: date) -> list[dict]:
    """
    Bangun daftar bucket untuk SETIAP tanggal dalam rentang.

    Tanggal yang tidak ada di rollup = gap: bucket masih hadir dengan
    avg_value=None dan is_gap=True (chart line putus, tooltip "no data",
    tidak dihitung ke baseline per Spec Bab 5).
    """
    data = {r["bucket_start"]: r for r in rows}
    buckets: list[dict] = []
    cur = time_range_start
    while cur <= time_range_end:
        r = data.get(cur)
        if r is None:
            buckets.append(
                {
                    "bucket_start": cur,
                    "avg_value": None,
                    "p95_value": None,
                    "max_value": None,
                    "sample_count": 0,
                    "is_gap": True,
                }
            )
        else:
            buckets.append(
                {
                    "bucket_start": r["bucket_start"],
                    "avg_value": float(r["avg_value"]) if r["avg_value"] is not None else None,
                    "p95_value": float(r["p95_value"]) if r["p95_value"] is not None else None,
                    "max_value": float(r["max_value"]) if r["max_value"] is not None else None,
                    "sample_count": r["sample_count"],
                    "is_gap": r["avg_value"] is None,
                }
            )
        cur += timedelta(days=1)
    return buckets


def get_allowlist(conn) -> list[dict]:
    """GET /api/v1/metrics -> [{metric_name, description}] (allowlist)."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT metric_name, description FROM demo.metric_allowlist ORDER BY metric_name"
        )
        return [{"metric_name": r["metric_name"], "description": r["description"]} for r in cur.fetchall()]


def _percentile(sorted_values: list[float], p: float) -> float:
    """p-th percentile (linear interpolation, seperti Excel/Pandas default)."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    k = (len(sorted_values) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(sorted_values[int(k)])
    d0 = sorted_values[int(f)] * (c - k)
    d1 = sorted_values[int(c)] * (k - f)
    return float(d0 + d1)


def _stddev(values: list[float]) -> float:
    """Population stddev (deterministik)."""
    if len(values) < 2:
        return 0.0
    m = statistics.mean(values)
    var = sum((v - m) ** 2 for v in values) / len(values)
    return math.sqrt(var)


def compute_baseline_and_anomalies(buckets: list[dict]) -> dict:
    """
    Spec Bab 5: Komputasi Baseline + Anomaly rule-based.

    Input buckets: list of {bucket_start, avg_value} (avg_value boleh None = gap).
    Return: {baseline: {median, p95, stddev}, anomalies: [{bucket_start, value, rule, ...}], gaps: [...]}
    """
    # Hanya bucket yang punya data dihitung ke baseline (gap diabaikan per Spec)
    values = [float(b["avg_value"]) for b in buckets if b.get("avg_value") is not None]

    if not values:
        return {
            "baseline": {"median": None, "p95": None, "stddev": None},
            "anomalies": [],
            "gaps": [b["bucket_start"] for b in buckets if b.get("avg_value") is None],
        }

    sorted_vals = sorted(values)
    baseline_median = float(median(values))
    baseline_p95 = _percentile(sorted_vals, 95)
    baseline_stddev = _stddev(values)

    anomalies: list[dict] = []
    two_stddev = 2.0 * baseline_stddev

    for b in buckets:
        if b.get("avg_value") is None:
            continue  # gap: tidak dicek anomali
        val = float(b["avg_value"])
        rule = None
        if val > baseline_p95:
            rule = "p95_exceeded"
        elif abs(val - baseline_median) > two_stddev:
            rule = "stddev_2x"
        if rule:
            anomalies.append(
                {
                    "bucket_start": str(b["bucket_start"]),
                    "value": round(val, 2),
                    "baseline_median": round(baseline_median, 2),
                    "baseline_p95": round(baseline_p95, 2),
                    "rule": rule,
                }
            )

    return {
        "baseline": {
            "median": round(baseline_median, 2),
            "p95": round(baseline_p95, 2),
            "stddev": round(baseline_stddev, 2),
        },
        "anomalies": anomalies,
        "gaps": [str(b["bucket_start"]) for b in buckets if b.get("avg_value") is None],
    }


def analyze(metric_name: str, time_range_start: date, time_range_end: date, conn) -> dict:
    """
    POST /api/v1/analyze logika inti.

    1. Validasi metrik ada di allowlist.
    2. Validasi rentang (90-365 hari, start <= end).
    3. Freshness: now - max(bucket_start). >7 warning; >30 blokir (423).
    4. Query rollup.metrics_daily untuk metrik + rentang.
    5. Jika tidak ada bucket -> 400 NO_DATA.
    6. Hitung baseline + anomali (deterministik).
    7. Tulis demo.query_log + demo.anomaly_result.
    8. Kembalikan response sesuai Spec Bab 3.
    """
    started_at = datetime.now(timezone.utc)

    # 1. Validasi metrik di allowlist
    with conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM demo.metric_allowlist WHERE metric_name = %s",
            (metric_name,),
        )
        if not cur.fetchone():
            _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
            raise _AppError(400, INVALID_METRIC, f"Metrik '{metric_name}' tidak ada di allowlist")

    # 2. Validasi rentang
    if time_range_start > time_range_end:
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(400, INVALID_RANGE, "time_range_start tidak boleh setelah time_range_end")

    days = (time_range_end - time_range_start).days + 1
    if days < settings.MIN_RANGE_DAYS:
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(400, INVALID_RANGE, f"Rentang minimal {settings.MIN_RANGE_DAYS} hari")
    if days > settings.MAX_RANGE_DAYS:
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(400, INVALID_RANGE, f"Rentang maksimal {settings.MAX_RANGE_DAYS} hari")

    # 3. Query rollup (read-only data)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT bucket_start, avg_value, p95_value, max_value, sample_count
            FROM rollup.metrics_daily
            WHERE metric_name = %s
              AND bucket_start BETWEEN %s AND %s
            ORDER BY bucket_start
            """,
            (metric_name, time_range_start, time_range_end),
        )
        rows = cur.fetchall()

    if not rows:
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(400, NO_DATA, "Tidak ada bucket data dalam rentang yang dipilih")

    # 4. Freshness: now - max(bucket_start) dalam seluruh rentang
    max_bucket = max(r["bucket_start"] for r in rows)
    now = datetime.now(timezone.utc).date()
    override = get_freshness_override()
    freshness_days = override if override is not None else (now - max_bucket).days

    freshness_status = "ok"
    if freshness_days > settings.FRESHNESS_BLOCK_DAYS:
        freshness_status = "blocked"
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(423, FRESHNESS_BLOCK, f"Data terlalu tua ({freshness_days} hari), analisis diblokir")
    elif freshness_days > settings.FRESHNESS_WARNING_DAYS:
        freshness_status = "warning"

    # 5. Komputasi baseline + anomali (gap diabaikan ke baseline, tapi tetap muncul di chart)
    full_buckets = _expand_buckets(rows, time_range_start, time_range_end)
    compute_input = [
        {"bucket_start": b["bucket_start"], "avg_value": b["avg_value"]} for b in full_buckets
    ]
    result = compute_baseline_and_anomalies(compute_input)

    chart_buckets = [
        {
            "bucket_start": str(b["bucket_start"]),
            "avg_value": round(b["avg_value"], 2) if b["avg_value"] is not None else None,
            "p95_value": round(b["p95_value"], 2) if b["p95_value"] is not None else None,
            "max_value": round(b["max_value"], 2) if b["max_value"] is not None else None,
            "sample_count": b["sample_count"],
            "is_gap": b["is_gap"],
        }
        for b in full_buckets
    ]

    duration_ms = int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)

    # 6. Tulis audit demo.query_log + demo.anomaly_result
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO demo.query_log (metric_name, time_range_start, time_range_end, status, created_at, duration_ms)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (metric_name, time_range_start, time_range_end, STATUS_SUCCESS, started_at, duration_ms),
        )
        query_log_id = cur.fetchone()["id"]

        for a in result["anomalies"]:
            cur.execute(
                """
                INSERT INTO demo.anomaly_result
                    (query_log_id, bucket_start, value, baseline_median, baseline_p95, rule, narration)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    query_log_id,
                    a["bucket_start"],
                    a["value"],
                    a["baseline_median"],
                    a["baseline_p95"],
                    a["rule"],
                    None,  # narration opsional (Gemini P2, default off)
                ),
            )

    return {
        "query_log_id": query_log_id,
        "metric_name": metric_name,
        "time_range": {
            "start": str(time_range_start),
            "end": str(time_range_end),
            "days": days,
        },
        "freshness": {
            "days": freshness_days,
            "status": freshness_status,
            "max_bucket": str(max_bucket),
        },
        "baseline": result["baseline"],
        "buckets": chart_buckets,
        "anomalies": result["anomalies"],
        "gaps": result["gaps"],
    }


def get_analyze(query_log_id: int, conn) -> dict | None:
    """GET /api/v1/analyze/{id} -> idempotent read (sama dengan response POST)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, metric_name, time_range_start, time_range_end, status, created_at, duration_ms
            FROM demo.query_log WHERE id = %s
            """,
            (query_log_id,),
        )
        log = cur.fetchone()
        if not log:
            return None

        cur.execute(
            """
            SELECT bucket_start, value, baseline_median, baseline_p95, rule, narration
            FROM demo.anomaly_result
            WHERE query_log_id = %s
            ORDER BY bucket_start
            """,
            (query_log_id,),
        )
        anomalies = cur.fetchall()

    # Re-ambil buckets dari rollup untuk merespons sama seperti POST
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT bucket_start, avg_value, p95_value, max_value, sample_count
            FROM rollup.metrics_daily
            WHERE metric_name = %s
              AND bucket_start BETWEEN %s AND %s
            ORDER BY bucket_start
            """,
            (log["metric_name"], log["time_range_start"], log["time_range_end"]),
        )
        rows = cur.fetchall()

    start_date = log["time_range_start"]
    end_date = log["time_range_end"]

    max_bucket = max(r["bucket_start"] for r in rows) if rows else end_date
    now = datetime.now(timezone.utc).date()
    override = get_freshness_override()
    freshness_days = override if override is not None else (now - max_bucket).days
    freshness_status = (
        "blocked"
        if freshness_days > settings.FRESHNESS_BLOCK_DAYS
        else "warning" if freshness_days > settings.FRESHNESS_WARNING_DAYS else "ok"
    )

    # Komputasi ulang baseline/anomali sama seperti POST (idempotent)
    full_buckets = _expand_buckets(rows, start_date, end_date)
    compute_input = [
        {"bucket_start": b["bucket_start"], "avg_value": b["avg_value"]} for b in full_buckets
    ]
    result = compute_baseline_and_anomalies(compute_input)

    buckets = [
        {
            "bucket_start": str(b["bucket_start"]),
            "avg_value": round(b["avg_value"], 2) if b["avg_value"] is not None else None,
            "p95_value": round(b["p95_value"], 2) if b["p95_value"] is not None else None,
            "max_value": round(b["max_value"], 2) if b["max_value"] is not None else None,
            "sample_count": b["sample_count"],
            "is_gap": b["is_gap"],
        }
        for b in full_buckets
    ]

    return {
        "query_log_id": log["id"],
        "metric_name": log["metric_name"],
        "time_range": {
            "start": str(start_date),
            "end": str(end_date),
            "days": (end_date - start_date).days + 1,
        },
        "freshness": {
            "days": freshness_days,
            "status": freshness_status,
            "max_bucket": str(max_bucket),
        },
        "baseline": result["baseline"],
        "buckets": buckets,
        "anomalies": [
            {
                "bucket_start": str(a["bucket_start"]),
                "value": float(a["value"]),
                "baseline_median": float(a["baseline_median"]),
                "baseline_p95": float(a["baseline_p95"]),
                "rule": a["rule"],
            }
            for a in anomalies
        ],
        "gaps": [str(b["bucket_start"]) for b in buckets if b["is_gap"]],
    }


def health(conn) -> dict:
    """GET /api/v1/health -> {rollup_ok, freshness_days, demo_schema_ok}."""
    rollup_ok = False
    demo_schema_ok = False
    freshness_days = None

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) AS c FROM rollup.metrics_daily")
            rollup_ok = cur.fetchone()["c"] > 0
            cur.execute("SELECT max(bucket_start) AS mb FROM rollup.metrics_daily")
            max_bucket = cur.fetchone()["mb"]
            if max_bucket:
                freshness_days = (datetime.now(timezone.utc).date() - max_bucket).days
            override = get_freshness_override()
            if override is not None:
                freshness_days = override
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) AS c FROM demo.metric_allowlist")
            demo_schema_ok = cur.fetchone()["c"] > 0
    except Exception:
        rollup_ok = False
        demo_schema_ok = False

    return {
        "rollup_ok": rollup_ok,
        "freshness_days": freshness_days,
        "demo_schema_ok": demo_schema_ok,
    }


def _write_query_log(conn, metric_name, start, end, status, duration_ms):
    """Tulis audit demo.query_log (dipakai untuk error path juga)."""
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO demo.query_log (metric_name, time_range_start, time_range_end, status, created_at, duration_ms)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (metric_name, start, end, status, datetime.now(timezone.utc), duration_ms),
            )
    except Exception:
        pass  # audit gagal tidak boleh pecahkan response utama


class _AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
