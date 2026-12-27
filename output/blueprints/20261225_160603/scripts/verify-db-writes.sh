#!/bin/bash
# Verifikasi query_log + anomaly_result tertulis setelah analyze
# Usage: bash scripts/verify-db-writes.sh

set -e

PGHOST="${PGHOST:-127.0.0.1}"
PGPORT="${PGPORT:-5432}"
PGDB="${PGDB:-metricview}"
APP_USER="${APP_USER:-metricview_app}"
APP_PASS="${APP_PASS:-metricview_app_secret}"
API_URL="${API_URL:-http://127.0.0.1:8000}"

export PGPASSWORD="$APP_PASS"

echo "=== VERIFY DB WRITES ==="
echo ""

# Test 1: POST /analyze
echo "[Step 1] Set freshness override = 0 (agar analyze tidak diblokir data tua)..."
curl -s -X POST "$API_URL/api/v1/__test__/freshness" \
  -H "Content-Type: application/json" \
  -d '{"days": 0}' > /dev/null
echo "  freshness override diset ke 0"

echo "[Step 2] POST /api/v1/analyze..."
RESPONSE=$(curl -s -X POST "$API_URL/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "metric_name": "cpu_usage",
    "time_range_start": "2025-09-01",
    "time_range_end": "2025-12-30"
  }')

QUERY_LOG_ID=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['query_log_id'])")
ANOMALY_COUNT=$(echo "$RESPONSE" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['anomalies']))")

echo "  query_log_id: $QUERY_LOG_ID"
echo "  anomaly_count (response): $ANOMALY_COUNT"

# Test 2: query_log row ada
echo "[Step 2] Verifikasi demo.query_log row..."
ROW=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" -t -c \
  "SELECT status, metric_name, time_range_start, time_range_end FROM demo.query_log WHERE id = $QUERY_LOG_ID;")

if [ -z "$ROW" ]; then
  echo "  ❌ FAIL: row query_log id=$QUERY_LOG_ID tidak ditemukan"
  exit 1
fi

echo "  row: $ROW"

if echo "$ROW" | grep -q "success.*cpu_usage.*2025-09-01.*2025-12-30"; then
  echo "  ✅ PASS: query_log row ada dengan status='success', metric_name, range cocok"
else
  echo "  ❌ FAIL: query_log row tidak cocok dengan expected"
  exit 1
fi

# Test 3: anomaly_result rows ada dan jumlahnya cocok
echo "[Step 3] Verifikasi demo.anomaly_result rows..."
DB_COUNT=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" -t -c \
  "SELECT count(*) FROM demo.anomaly_result WHERE query_log_id = $QUERY_LOG_ID;" | tr -d ' ')

echo "  DB count: $DB_COUNT | Response count: $ANOMALY_COUNT"

if [ "$DB_COUNT" = "$ANOMALY_COUNT" ]; then
  echo "  ✅ PASS: DB count == response count"
else
  echo "  ❌ FAIL: DB count ($DB_COUNT) != response count ($ANOMALY_COUNT)"
  exit 1
fi

# Test 4: rule values valid
echo "[Step 4] Verifikasi rule values..."
RULES=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" -t -A -c \
  "SELECT string_agg(DISTINCT rule, ', ') FROM demo.anomaly_result WHERE query_log_id = $QUERY_LOG_ID;")
echo "  rules: $RULES"

if echo "$RULES" | grep -qE "p95_exceeded|stddev_2x"; then
  echo "  ✅ PASS: rule values valid ($RULES)"
else
  echo "  ❌ FAIL: rule values tidak valid"
  exit 1
fi

echo ""
echo "=== SEMUA TEST DB WRITES LOLOS ==="
