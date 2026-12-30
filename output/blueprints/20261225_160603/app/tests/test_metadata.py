"""Integration tests Metric Metadata (PRD 2.5 / 11.1)."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_metrics_returns_full_metadata():
    r = client.get("/api/v1/metrics")
    assert r.status_code == 200
    rows = {m["metric_name"]: m for m in r.json()}
    assert set(rows) == {"cpu_usage", "disk_io", "mem_usage"}
    assert rows["cpu_usage"] == {
        "metric_name": "cpu_usage",
        "description": "CPU usage average",
        "unit": "%",
        "owner": "platform",
    }
    assert rows["mem_usage"]["unit"] == "%"
    assert rows["disk_io"]["unit"] == "MB/s"
    assert rows["disk_io"]["owner"] == "storage"
