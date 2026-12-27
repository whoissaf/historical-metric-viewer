# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: SRE / on-call engineer (pengguna harian) yang sedang melakukan investigasi insiden dan butuh pola metrik >90 hari dalam waktu singkat. Secondary: Tim Observability (pemilik data, pilot); Head of SRE (economic buyer). DBA hanya reviewer akses.

## Product Purpose

Viewer metrik historis >90 hari yang menampilkan grafik + anomali + baseline dalam <30 detik dari `MetricRollup` (dataset sampel), tanpa SQL bebas dan tanpa konfigurasi. Satu metrik per analisis, rentang 90–365 hari, granularity harian. Bertujuan mengecilkan waktu diagnosis saat insiden berlangsung.

## Positioning

Melengkapi (bukan mengganti) Grafana/Datadog yang berfokus monitoring real-time. Viewer ini untuk investigasi historis cepat. Klaim aman: "dataset sampel", "read-only rollup", "anomali rule-based". Tidak klaim: produksi, real-time, AI mendeteksi akar penyebab.

## Operating Context

Digunakan saat investigasi insiden, di bawah tekanan waktu. Wizard 3 langkah terkunci (Input → Analyze → Visual) untuk meminimalkan kurva belajar. URL state share untuk link hasil. Tidak ada auth di demo lokal; API key simple untuk pilot.

## Capabilities and Constraints

- Wizard 3 langkah terkunci (Input → Analyze → Visual), auto-unlock; tidak ada tombol `Run Report` terpisah.
- Dropdown Metric (allowlist: cpu_usage, mem_usage, disk_io) + dropdown TimeRange (90–365 hari) + tombol Analyze.
- Freshness badge: hijau ≤7 hari, kuning 8–30 hari, merah >30 hari (blokir).
- Chart line untuk seluruh TimeRange; marker Anomaly; tooltip value / baseline_median / baseline_p95 / rule.
- Panel Anomali dengan aturan p95_exceeded + stddev_2x (rule-based, deterministik, tanpa ML).
- URL state share: metric_name, time_range_start, time_range_end di query params; refresh memulihkan state.
- Narasi Gemini opsional (P2, feature flag default OFF), fallback template rule-based.
- Audit: setiap POST /api/v1/analyze menulis demo.query_log; setiap anomali menulis demo.anomaly_result.
- Tidak ada SQL bebas, tidak ada EXPLAIN ANALYZE / benchmark, tidak ada rekomendasi indeks, tidak ada DDL otomatis, tidak ada ekspor CSV/PDF, tidak ada RBAC, tidak ada multi-metrik overlay.
- Istilah UI/API harus mengikuti glossary spec.txt (tidak boleh pakai sinonim dilarang: "spike", "outlier", "lag", "window", "raw table", dll).
- Backend sudah tersedia: FastAPI di `http://127.0.0.1:8000`, endpoint `/api/v1/metrics`, `/api/v1/analyze`, `/api/v1/analyze/{id}`, `/api/v1/health`.

## Brand Commitments

Nama kerja: "Historical Metric Viewer". Dataset label: `sample_dataset`. Klaim aman yang boleh dipakai di UI/pitch.

## Evidence on Hand

- `prd.txt` + `spec.txt` di root (PRD + spec lengkap, termasuk glossary, ADR-001 s/d ADR-012, skenario alur kerja S1–S10).
- Backend FastAPI sudah terimplementasi dan diuji (16 tes passed).
- Dataset sampel seed: 3 metrik × 120 hari di PostgreSQL.

## Product Principles

1. Aha moment <30 detik: pilih metrik → grafik terrender cepat.
2. Deterministik dan bisa dijelaskan: anomali rule-based, tanpa ML.
3. Jujur tentang data: dataset sampel, label eksplisit di UI, tidak klaim produksi.
4. Terkunci hingga valid: langkah berikutnya tidak bisa diakses sebelum langkah sebelumnya valid.
5. Semua angka di UI berasal dari DB (demo.query_log / demo.anomaly_result), bukan estimasi.

## Accessibility & Inclusion

WCAG 2.2 AA target: kontras warna, navigasi keyboard, label arahan untuk screen reader, freshness badge tidak hanya mengandalkan warna (tambahkan ikon/teks status).
