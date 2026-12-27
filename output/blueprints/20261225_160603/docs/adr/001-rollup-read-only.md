# ADR-001: Rollup metrics_daily read-only untuk role app

- **Status:** Accepted
- **Tanggal:** 2026-12-25
- **Konteks:** Historical Metric Viewer v1

## Konteks

Aplikasi Historical Metric Viewer membaca metrik historis >90 hari dari tabel
`rollup.metrics_daily`. Tabel ini diisi oleh proses seed (`__test__/seed`,
role `test_admin`) dan tidak boleh diubah oleh aplikasi saat runtime.

Kebutuhan keamanan (spec A12, F1):
- Role aplikasi (`metricview_app`) hanya boleh SELECT dari `rollup.*`.
- Role aplikasi boleh INSERT/UPDATE ke `demo.*` (query_log, anomaly_result).
- Jika role aplikasi punya akses write ke `rollup.*`, ada risiko:
  - Aplikasi bisa memodifikasi data historis (integritas rusak).
  - Bug di kode bisa menulis tanpa disadari.
  - Klaim "read-only dua lapis" tidak bisa dipertahankan.

## Keputusan

`rollup.metrics_daily` bersifat **read-only** untuk role `metricview_app`.
Write hanya boleh dilakukan oleh role `test_admin` (seed) atau role admin
lain di luar aplikasi.

Ditegakkan di dua lapis:
1. **Database privilege** — `metricview_app` hanya diberi SELECT pada `rollup.*`.
   `INSERT`/`UPDATE`/`DELETE` ditolak oleh Postgres (`InsufficientPrivilege`).
2. **Kode aplikasi** — `app/core/db.py` menyediakan `get_readonly_connection()`
   untuk rollup (role `metricview_ro`) dan `get_connection()` untuk demo
   (role `metricview_app` dengan write ke `demo.*` saja).

Referensi di kode:
- `app/core/db.py`: `get_connection()`, `get_readonly_connection()`
- `app/routers/test_seed.py` baris 15: komentar "Rollup sengaja read-only
  untuk role app (ADR-001)"
- `app/tests/test_api.py` test 12: `test_readonly_role_cannot_write_rollup`

## Konsekuensi

**Positif:**
- Aplikasi tidak bisa memodifikasi data historis, bahkan jika ada bug.
- Klaim "read-only dua lapis" bisa diverifikasi: (a) role DB, (b) kode.
- Audit trail (`demo.query_log`, `demo.anomaly_result`) terpisah dari data baca.

**Negatif / trade-off:**
- Seed harus pakai role admin terpisah (`test_admin` / `TEST_ADMIN_DSN`).
  Tidak bisa pakai role aplikasi.
- Test yang butuh menulis ke rollup (mis. `test_analyze_detects_gaps`) harus
  pakai role admin, bukan role aplikasi.
- Startup check wajib: aplikasi harus menolak start jika role aplikasi punya
  write ke `rollup.*`. (Check ini belum diimplementasikan — lihat Bab 11.)

## Alternatif yang ditolak

1. **Role tunggal untuk semua** — role aplikasi bisa SELECT + INSERT ke semua
   schema. Ditolak: melanggar prinsip least privilege, tidak bisa klaim
   "read-only dua lapis".

2. **Read-only di kode saja (tanpa role DB terpisah)** — validasi hanya di
   kode aplikasi. Ditolak: jika ada bug atau SQL injection, tidak ada lapis
   kedua. Role DB adalah defense-in-depth.

3. **Rollup di DB terpisah (bukan schema terpisah)** — DB rollup sendiri,
   DB demo sendiri. Ditolak: kompleksitas operasional lebih tinggi untuk
   scope demo 48 jam. Schema terpisah di DB yang sama cukup untuk v1.

## Status implementasi (per 2026-12-27)

| Item | Status |
|---|---|
| Role `metricview_app` SELECT-only di `rollup.*` | ✅ Ada di `app/core/db.py` |
| Role `metricview_app` write di `demo.*` | ✅ Ada |
| Role `test_admin` untuk seed | ✅ Ada di `test_seed.py` |
| Test `test_readonly_role_cannot_write_rollup` | ✅ Ditulis (Bab 4 test 12), 0 dieksekusi |
| Startup check (refuse start jika role salah) | ❌ Belum diimplementasikan |
| Test `test_startup_fails_if_role_too_broad` | ❌ Belum ditulis |

## Referensi

- Spec A12: read-only role verification (startup check)
- Spec F1: AST Safety Guardrail & Read-Only Boundary (di-cut dari scope v1)
- Bab 11 laporan: READ-ONLY ROLE VERIFICATION — DITULIS, TIDAK DIEKSEKUSI
- Bab 4 test 12: test_readonly_role_cannot_write_rollup
