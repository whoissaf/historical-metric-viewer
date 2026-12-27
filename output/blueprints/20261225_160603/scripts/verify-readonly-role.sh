#!/bin/bash
# Verifikasi read-only role untuk rollup.metrics_daily
# Usage: bash scripts/verify-readonly-role.sh

set -e

PGHOST="${PGHOST:-127.0.0.1}"
PGPORT="${PGPORT:-5432}"
PGDB="${PGDB:-metricview}"
APP_USER="${APP_USER:-metricview_app}"
APP_PASS="${APP_PASS:-metricview_app_secret}"

export PGPASSWORD="$APP_PASS"

echo "=== VERIFY READ-ONLY ROLE ==="
echo "Host: $PGHOST:$PGPORT | DB: $PGDB | App user: $APP_USER"
echo ""

# Test 1: SELECT dari rollup harus BERHASIL
echo "[Test 1] SELECT dari rollup.metrics_daily (harus berhasil)..."
if psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" \
  -c "SELECT count(*) FROM rollup.metrics_daily;" > /dev/null 2>&1; then
  echo "  ✅ PASS: SELECT berhasil"
else
  echo "  ❌ FAIL: SELECT gagal — role app tidak bisa baca rollup"
  exit 1
fi

# Test 2: INSERT ke rollup harus GAGAL (permission denied)
echo "[Test 2] INSERT ke rollup.metrics_daily (harus ditolak)..."
if psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" \
  -c "INSERT INTO rollup.metrics_daily (metric_name, bucket_start, avg_value) VALUES ('__verify__', '2020-01-01', 0);" 2>&1 \
  | grep -q "permission denied"; then
  echo "  ✅ PASS: INSERT ditolak (permission denied)"
else
  echo "  ❌ FAIL: INSERT berhasil — role app TIDAK read-only!"
  exit 1
fi

# Test 3: INSERT ke demo.query_log harus BERHASIL
echo "[Test 3] INSERT ke demo.query_log (harus berhasil)..."
if psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" \
  -c "INSERT INTO demo.query_log (metric_name, time_range_start, time_range_end, status) VALUES ('__verify__', '2020-01-01', '2020-12-31', 'failed') RETURNING id;" > /dev/null 2>&1; then
  echo "  ✅ PASS: INSERT ke demo.query_log berhasil"
  # Cleanup
  psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" \
    -c "DELETE FROM demo.query_log WHERE metric_name = '__verify__';" > /dev/null 2>&1
else
  echo "  ❌ FAIL: INSERT ke demo.query_log gagal — role app harus bisa tulis demo.*"
  exit 1
fi

# Test 4: has_table_privilege
echo "[Test 4] has_table_privilege checks..."
PRIV_ROLLUP=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" -t -A -c \
  "SELECT has_table_privilege(current_user, 'rollup.metrics_daily', 'INSERT');" | tr -d ' ')
PRIV_DEMO=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_USER" -d "$PGDB" -t -A -c \
  "SELECT has_table_privilege(current_user, 'demo.query_log', 'INSERT');" | tr -d ' ')

if [ "$PRIV_ROLLUP" = "f" ] || [ "$PRIV_ROLLUP" = "false" ]; then
  echo "  ✅ PASS: INSERT rollup = false (read-only)"
else
  echo "  ❌ FAIL: INSERT rollup = $PRIV_ROLLUP (harus false)"
  exit 1
fi

if [ "$PRIV_DEMO" = "t" ] || [ "$PRIV_DEMO" = "true" ]; then
  echo "  ✅ PASS: INSERT demo.query_log = true (writable)"
else
  echo "  ❌ FAIL: INSERT demo.query_log = $PRIV_DEMO (harus true)"
  exit 1
fi

echo ""
echo "=== SEMUA TEST READ-ONLY ROLE LOLOS ==="
