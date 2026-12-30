"""
Layanan inti Historical Metric Viewer (backend).

Kontrak API mengikuti Spec Bab 3 + PRD v1.0 Complete:
- GET  /api/v1/metrics             -> allowlist + metadata (unit, owner, description)
- POST /api/v1/analyze             -> validasi + query rollup + baseline/anomali + audit
- POST /api/v1/analyze/compare     -> current vs previous period + delta
- GET  /api/v1/analyze/{id}        -> idempotent read
- GET  /api/v1/health              -> rollup_ok, freshness_days, demo_schema_ok

Semua angka di UI berasal dari DB (demo.query_log / demo.anomaly_result), bukan estimasi.
"""
from __future__ import annotations

import math
import statistics
from datetime import date, datetime, timedelta, timezone
from statistics import median

from app.core.config import settings
from app.core.db import get_connection
from app.core.schema import serialize_anomaly_config
from app.core.test_state import get_freshness_override

# --- Error codes (Spec Bab 3 + PRD 6.2) ---
INVALID_METRIC = "INVALID_METRIC"
INVALID_RANGE = "INVALID_RANGE"
NO_DATA = "NO_DATA"
FRESHNESS_BLOCK = "FRESHNESS_BLOCK"
NOT_FOUND = "NOT_FOUND"
INTERNAL = "INTERNAL"
TIMEOUT = "TIMEOUT"
NETWORK = "NETWORK"
UNKNOWN = "UNKNOWN"

STATUS_SUCCESS = "success"
STATUS_BLOCKED = "blocked"
STATUS_FAILED = "failed"

VALID_GRANULARITIES = ("day", "week")


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _monday(d: date) -> date:
    """Senin dari minggu yang berisi tanggal d (PRD 2.8)."""
    return d - timedelta(days=d.weekday())


def _normalize_value(value) -> float | None:
    """Nilai terukur harus finite; NaN/Inf/null diperlakukan sebagai gap."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _query_rollup(conn, metric_name: str, start: date, end: date, granularity: str = "day") -> list[dict]:
    """Query rollup.metrics_daily (read-only) dengan agregasi day atau week."""
    with conn.cursor() as cur:
        if granularity == "week":
            cur.execute(
                """
                SELECT date_trunc('week', bucket_start)::date AS bucket_start,
                       avg(avg_value) AS avg_value,
                       max(p95_value) AS p95_value,
                       max(max_value) AS max_value,
                       sum(sample_count) AS sample_count
                FROM rollup.metrics_daily
                WHERE metric_name = %s
                  AND bucket_start BETWEEN %s AND %s
                GROUP BY 1
                ORDER BY 1
                """,
                (metric_name, start, end),
            )
        else:
            cur.execute(
                """
                SELECT bucket_start, avg_value, p95_value, max_value, sample_count
                FROM rollup.metrics_daily
                WHERE metric_name = %s
                  AND bucket_start BETWEEN %s AND %s
                ORDER BY bucket_start
                """,
                (metric_name, start, end),
            )
        return cur.fetchall()


def _expand_buckets(
    rows: list[dict],
    time_range_start: date,
    time_range_end: date,
    granularity: str = "day",
) -> list[dict]:
    """
    Bangun daftar bucket untuk SETIAP titik waktu dalam rentang.

    Tanggal/minggu yang tidak ada di rollup = gap: bucket tetap hadir dengan
    avg_value=None dan is_gap=True (chart line putus, tooltip "no data",
    tidak dihitung ke baseline per Spec Bab 5).
    """
    data = {r["bucket_start"]: r for r in rows}
    buckets: list[dict] = []

    if granularity == "week":
        cur = _monday(time_range_start)
        last = _monday(time_range_end)
        step = timedelta(days=7)
    else:
        cur = time_range_start
        last = time_range_end
        step = timedelta(days=1)

    while cur <= last:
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
            avg = _normalize_value(r["avg_value"])
            buckets.append(
                {
                    "bucket_start": r["bucket_start"],
                    "avg_value": avg,
                    "p95_value": _normalize_value(r["p95_value"]),
                    "max_value": _normalize_value(r["max_value"]),
                    "sample_count": int(r["sample_count"]) if r["sample_count"] is not None else 0,
                    "is_gap": avg is None,
                }
            )
        cur += step
    return buckets


def _shape_buckets(full_buckets: list[dict]) -> list[dict]:
    return [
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


def get_allowlist(conn) -> list[dict]:
    """GET /api/v1/metrics -> [{metric_name, description, unit, owner}]."""
    with conn.cursor() as cur:
        cur.execute(
            """SELECT metric_name, description, unit, owner
               FROM demo.metric_allowlist ORDER BY metric_name"""
        )
        return [
            {
                "metric_name": r["metric_name"],
                "description": r["description"],
                "unit": r["unit"],
                "owner": r["owner"],
            }
            for r in cur.fetchall()
        ]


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


def compute_baseline_and_anomalies(
    buckets: list[dict], anomaly_config: dict | None = None
) -> dict:
    """
    Spec Bab 5 + PRD 2.10: Komputasi Baseline + Anomaly rule-based.

    anomaly_config opsional:
      - p95_threshold: float | None -> rule 'custom_p95'
      - stddev_multiplier: float | None (default 2) -> rule 'custom_stddev'
    Default (tanpa config) mempertahankan perilaku v1.0 MVP persis.
    """
    config = anomaly_config or {}
    custom_p95 = config.get("p95_threshold")
    custom_stddev = config.get("stddev_multiplier")
    has_custom = custom_p95 is not None or custom_stddev is not None

    # Hanya bucket finite yang punya data dihitung ke baseline (gap/NaN diabaikan)
    values = [
        v
        for b in buckets
        if (v := _normalize_value(b.get("avg_value"))) is not None
    ]

    if not values:
        return {
            "baseline": {"median": None, "p95": None, "stddev": None},
            "anomalies": [],
            "gaps": [str(b["bucket_start"]) for b in buckets if _normalize_value(b.get("avg_value")) is None],
        }

    sorted_vals = sorted(values)
    baseline_median = float(median(values))
    baseline_p95 = _percentile(sorted_vals, 95)
    baseline_stddev = _stddev(values)

    anomalies: list[dict] = []
    two_stddev = 2.0 * baseline_stddev
    custom_stddev_limit = float(custom_stddev) * baseline_stddev if custom_stddev is not None else None

    for b in buckets:
        val = _normalize_value(b.get("avg_value"))
        if val is None:
            continue  # gap / NaN: tidak dicek anomali
        rule = None
        if has_custom:
            if custom_p95 is not None and val > float(custom_p95):
                rule = "custom_p95"
            elif custom_stddev_limit is not None and abs(val - baseline_median) > custom_stddev_limit:
                rule = "custom_stddev"
        else:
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
        "gaps": [str(b["bucket_start"]) for b in buckets if _normalize_value(b.get("avg_value")) is None],
    }


def _pct_delta(current: float | None, previous: float | None) -> float | None:
    """(current - previous) / previous * 100; bagi nol -> None (PRD 10.4)."""
    if current is None or previous is None or previous == 0:
        return None
    return round((current - previous) / previous * 100, 2)


def compute_delta(current: dict, previous: dict) -> dict:
    """Delta median, p95 (persen) dan jumlah anomaly (selisih) untuk Compare."""
    return {
        "median_pct": _pct_delta(current["baseline"].get("median"), previous["baseline"].get("median")),
        "p95_pct": _pct_delta(current["baseline"].get("p95"), previous["baseline"].get("p95")),
        "anomaly_count": len(current["anomalies"]) - len(previous["anomalies"]),
    }


def previous_period(start: date, end: date) -> tuple[date, date]:
    """Periode sebelumnya dengan panjang sama, berakhir di start - 1 hari."""
    days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    return prev_start, prev_end


def analyze(
    metric_name: str,
    time_range_start: date,
    time_range_end: date,
    conn,
    granularity: str = "day",
    anomaly_config: dict | None = None,
    enforce_freshness: bool = True,
) -> dict:
    """
    POST /api/v1/analyze logika inti (+ opsi granularity & anomaly_config).

    1. Validasi metrik ada di allowlist.
    2. Validasi rentang (90-365 hari, start <= end) & granularity.
    3. Query rollup.metrics_daily (day / week aggregation).
    4. Jika tidak ada bucket -> 400 NO_DATA.
    5. Freshness: now - max(bucket_start). >7 warning; >30 blokir (423).
       enforce_freshness=False dipakai oleh compute_compare untuk periode historis.
    6. Hitung baseline + anomali (deterministik, gap diabaikan).
    7. Tulis demo.query_log + demo.anomaly_result.
    """
    started_at = datetime.now(timezone.utc)

    if granularity not in VALID_GRANULARITIES:
        raise _AppError(400, INVALID_RANGE, f"Granularity harus salah satu dari {VALID_GRANULARITIES}")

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
    rows = _query_rollup(conn, metric_name, time_range_start, time_range_end, granularity)

    if not rows:
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(400, NO_DATA, "Tidak ada bucket data dalam rentang yang dipilih")

    # 4. Freshness: now - max(bucket_start) dalam seluruh rentang
    max_bucket = max(r["bucket_start"] for r in rows)
    now = datetime.now(timezone.utc).date()
    override = get_freshness_override()
    freshness_days = override if override is not None else (now - max_bucket).days

    freshness_status = "ok"
    if enforce_freshness and freshness_days > settings.FRESHNESS_BLOCK_DAYS:
        freshness_status = "blocked"
        _write_query_log(conn, metric_name, time_range_start, time_range_end, STATUS_BLOCKED, None)
        raise _AppError(423, FRESHNESS_BLOCK, f"Data terlalu tua ({freshness_days} hari), analisis diblokir")
    elif freshness_days > settings.FRESHNESS_WARNING_DAYS:
        freshness_status = "warning"

    # 5. Komputasi baseline + anomali (gap diabaikan ke baseline, tetap muncul di chart)
    full_buckets = _expand_buckets(rows, time_range_start, time_range_end, granularity)
    compute_input = [
        {"bucket_start": b["bucket_start"], "avg_value": b["avg_value"]} for b in full_buckets
    ]
    result = compute_baseline_and_anomalies(compute_input, anomaly_config)
    chart_buckets = _shape_buckets(full_buckets)

    duration_ms = int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)

    # 6. Tulis audit demo.query_log + demo.anomaly_result
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO demo.query_log
                (metric_name, time_range_start, time_range_end, status, created_at, duration_ms, granularity, anomaly_config)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                metric_name,
                time_range_start,
                time_range_end,
                STATUS_SUCCESS,
                started_at,
                duration_ms,
                granularity,
                serialize_anomaly_config(anomaly_config),
            ),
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
        "granularity": granularity,
        "anomaly_config": anomaly_config or {},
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


def compute_compare(
    metric_name: str,
    time_range_start: date,
    time_range_end: date,
    conn,
    granularity: str = "day",
    anomaly_config: dict | None = None,
) -> dict:
    """POST /api/v1/analyze/compare (PRD 2.4): current vs previous period + delta.

    Compare tidak dipersist (PRD 7.2), tetapi kedua analisis tetap ditulis ke
    demo.query_log agar dapat di-read via GET /analyze/{id}. Freshness tidak
    memblokir periode historis (enforce_freshness=False), namun status tetap
    dilaporkan pada masing-masing period.
    """
    prev_start, prev_end = previous_period(time_range_start, time_range_end)
    current = analyze(
        metric_name, time_range_start, time_range_end, conn,
        granularity=granularity, anomaly_config=anomaly_config, enforce_freshness=False,
    )
    previous = analyze(
        metric_name, prev_start, prev_end, conn,
        granularity=granularity, anomaly_config=anomaly_config, enforce_freshness=False,
    )
    return {
        "current": current,
        "previous": previous,
        "delta": compute_delta(current, previous),
    }


def get_analyze(query_log_id: int, conn) -> dict | None:
    """GET /api/v1/analyze/{id} -> idempotent read (sama dengan response POST)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, metric_name, time_range_start, time_range_end, status, created_at,
                   duration_ms, granularity, anomaly_config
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

    granularity = log.get("granularity") or "day"
    anomaly_config = log.get("anomaly_config") or {}
    start_date = log["time_range_start"]
    end_date = log["time_range_end"]
    rows = _query_rollup(conn, log["metric_name"], start_date, end_date, granularity)

    max_bucket = max((r["bucket_start"] for r in rows), default=end_date)
    now = datetime.now(timezone.utc).date()
    override = get_freshness_override()
    freshness_days = override if override is not None else (now - max_bucket).days
    freshness_status = (
        "blocked"
        if freshness_days > settings.FRESHNESS_BLOCK_DAYS
        else "warning" if freshness_days > settings.FRESHNESS_WARNING_DAYS else "ok"
    )

    full_buckets = _expand_buckets(rows, start_date, end_date, granularity)
    compute_input = [
        {"bucket_start": b["bucket_start"], "avg_value": b["avg_value"]} for b in full_buckets
    ]
    result = compute_baseline_and_anomalies(compute_input, anomaly_config)
    buckets = _shape_buckets(full_buckets)

    return {
        "query_log_id": log["id"],
        "metric_name": log["metric_name"],
        "granularity": granularity,
        "anomaly_config": anomaly_config,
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
        "anomalies": result["anomalies"] or [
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
