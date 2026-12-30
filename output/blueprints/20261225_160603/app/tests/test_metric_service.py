"""Unit tests untuk compute_baseline_and_anomalies & delta (tanpa DB)."""
from app.services.metric_service import compute_baseline_and_anomalies, compute_delta


def test_baseline_median_p95_stddev():
    buckets = [
        {"bucket_start": "2026-01-01", "avg_value": 10.0},
        {"bucket_start": "2026-01-02", "avg_value": 12.0},
        {"bucket_start": "2026-01-03", "avg_value": 11.0},
        {"bucket_start": "2026-01-04", "avg_value": 50.0},
        {"bucket_start": "2026-01-05", "avg_value": 10.5},
    ]
    r = compute_baseline_and_anomalies(buckets)
    assert r["baseline"]["median"] == 11.0
    assert r["baseline"]["p95"] > 0
    assert r["baseline"]["stddev"] > 0
    # 50.0 harus p95_exceeded
    assert any(a["rule"] == "p95_exceeded" and a["bucket_start"] == "2026-01-04" for a in r["anomalies"])


def test_gap_ignored_in_baseline_and_not_anomaly():
    buckets = [
        {"bucket_start": "2026-01-01", "avg_value": 10.0},
        {"bucket_start": "2026-01-02", "avg_value": None},  # gap
        {"bucket_start": "2026-01-03", "avg_value": 10.0},
    ]
    r = compute_baseline_and_anomalies(buckets)
    assert "2026-01-02" in r["gaps"]
    assert len(r["anomalies"]) == 0
    # baseline dihitung hanya dari 10.0 dan 10.0
    assert r["baseline"]["median"] == 10.0
    assert r["baseline"]["p95"] == 10.0


def test_all_gaps_returns_empty_baseline():
    buckets = [
        {"bucket_start": "2026-01-01", "avg_value": None},
        {"bucket_start": "2026-01-02", "avg_value": None},
    ]
    r = compute_baseline_and_anomalies(buckets)
    assert r["baseline"]["median"] is None
    assert r["baseline"]["p95"] is None
    assert r["baseline"]["stddev"] is None
    assert r["anomalies"] == []
    assert len(r["gaps"]) == 2


def test_stddev_2x_rule():
    # nilai ~10 semua, satu nilai 30 => deviasi besar, triggered stddev_2x
    buckets = [
        {"bucket_start": f"2026-01-0{d}", "avg_value": 10.0} for d in range(1, 10)
    ] + [{"bucket_start": "2026-01-10", "avg_value": 30.0}]
    r = compute_baseline_and_anomalies(buckets)
    assert len(r["anomalies"]) >= 1
    assert any(a["rule"] in ("p95_exceeded", "stddev_2x") for a in r["anomalies"])


def test_single_value_bucket():
    buckets = [{"bucket_start": "2026-01-01", "avg_value": 42.0}]
    r = compute_baseline_and_anomalies(buckets)
    assert r["baseline"]["median"] == 42.0
    assert r["baseline"]["p95"] == 42.0
    assert r["baseline"]["stddev"] == 0.0
    assert r["anomalies"] == []


def test_negative_metric_value():
    buckets = [
        {"bucket_start": f"2026-01-{d:02d}", "avg_value": -10.0} for d in range(1, 6)
    ] + [{"bucket_start": "2026-01-06", "avg_value": -40.0}]
    r = compute_baseline_and_anomalies(buckets)
    assert r["baseline"]["median"] == -10.0
    assert r["baseline"]["p95"] == -10.0
    assert len(r["anomalies"]) == 1
    assert r["anomalies"][0]["value"] == -40.0


def test_null_metric_value():
    buckets = [
        {"bucket_start": "2026-01-01", "avg_value": 10.0},
        {"bucket_start": "2026-01-02", "avg_value": None},
        {"bucket_start": "2026-01-03", "avg_value": 10.0},
    ]
    r = compute_baseline_and_anomalies(buckets)
    assert r["gaps"] == ["2026-01-02"]
    assert r["baseline"]["median"] == 10.0
    assert r["anomalies"] == []


def test_nan_metric_value():
    buckets = [
        {"bucket_start": "2026-01-01", "avg_value": 10.0},
        {"bucket_start": "2026-01-02", "avg_value": float("nan")},
        {"bucket_start": "2026-01-03", "avg_value": 10.0},
    ]
    r = compute_baseline_and_anomalies(buckets)
    assert r["gaps"] == ["2026-01-02"]
    assert r["baseline"]["median"] == 10.0
    assert r["baseline"]["p95"] == 10.0
    assert r["anomalies"] == []


def test_anomaly_config_custom_rules():
    buckets = [
        {"bucket_start": f"2026-01-{d:02d}", "avg_value": 50.0} for d in range(1, 10)
    ] + [{"bucket_start": "2026-01-10", "avg_value": 95.0}]
    default = compute_baseline_and_anomalies(buckets)
    custom = compute_baseline_and_anomalies(buckets, {"p95_threshold": 100.0})
    assert len(default["anomalies"]) >= 1
    assert custom["anomalies"] == []
    strict = compute_baseline_and_anomalies(buckets, {"p95_threshold": 60.0})
    assert len(strict["anomalies"]) == 1
    assert strict["anomalies"][0]["rule"] == "custom_p95"
    std = compute_baseline_and_anomalies(buckets, {"stddev_multiplier": 0.1})
    assert any(a["rule"] == "custom_stddev" for a in std["anomalies"])


def test_compute_delta_division_by_zero_and_zero_current():
    cur = {"baseline": {"median": 10.0, "p95": 20.0}, "anomalies": [1, 2]}
    assert compute_delta(cur, {"baseline": {"median": 0.0, "p95": 0.0}, "anomalies": []}) == {
        "median_pct": None, "p95_pct": None, "anomaly_count": 2,
    }
    zero_cur = {"baseline": {"median": 0.0, "p95": 0.0}, "anomalies": []}
    assert compute_delta(zero_cur, cur) == {
        "median_pct": -100.0, "p95_pct": -100.0, "anomaly_count": -2,
    }
