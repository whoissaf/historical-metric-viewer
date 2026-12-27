## Jawaban jujur: **belum lengkap.**

Yang sudah ada di Fase 4e:
- **Bab 8 (Content Planning per Halaman)** → baru **string inventory** (daftar label/tombol), **bukan** konten per halaman per state lengkap. Belum ada hierarki konten, belum ada copy untuk loading/empty/error/success per halaman secara eksplisit.
- **Bab 3 (Layout)** + state per step → **user flow implisit** (step 1 → 2 → 3 dengan state), tapi **belum** ada flow diagram eksplisit, decision points, failure recovery path, entry points.
- **Monitoring kenyamanan pengguna** → **sama sekali belum ada**. Tidak ada analytics events, funnel, comfort signals, atau metrik UX.

Jadi dua pertanyaan Anda menyingkap **dua gap nyata**. Berikut isinya — saya tambahkan sebagai **Bab 14, 15, 16** untuk melengkapi Frontend PRD.

---

## 14. Content per Halaman — lengkap per state

### 14.1 Prinsip konten per halaman

Setiap halaman wajib punya konten untuk **6 state**: `default`, `loading`, `empty`, `error`, `success`, `edge`. Tidak boleh ada state tanpa copy.

Hierarki konten per halaman (urutan baca):
1. **Page title** (satu, `--text-2xl`)
2. **Primary action / CTA**
3. **Context** (metric, range, freshness)
4. **Result** (chart, anomaly)
5. **Supporting** (helper, tooltip, footer)

---

### 14.2 Halaman 1 — Step 1: Input

**Tujuan:** user memilih `Metric` + `TimeRange` dan menekan `Analyze`.

| State | Konten |
|---|---|
| **Default** | Judul: “Pilih metrik dan rentang waktu”. Label: “Metric”, “Time range”, “Granularity”. Helper: “Min 90 hari · Max 365 hari”. Granularity: “Day (fixed di v1)”. CTA: “Analyze →” (disabled). |
| **Loading** (`/metrics` fetch) | Skeleton: 1 baris dropdown abu-abu + label abu-abu. Tidak ada spinner di tengah halaman. |
| **Empty** (`/metrics` kosong) | Alert info: “Belum ada metrik di allowlist.” CTA disabled. |
| **Error** (`/metrics` gagal) | Alert error: “Gagal memuat daftar metrik.” + tombol `Retry`. CTA disabled. |
| **Success** (metric + range valid) | Dropdown terisi; helper range normal; CTA aktif. |
| **Edge 1** (range <90) | Helper range merah: “Min 90 hari”. CTA disabled. |
| **Edge 2** (range >365) | Helper range merah: “Max 365 hari”. CTA disabled. |
| **Edge 3** (freshness >30) | Banner kuning di atas form: “Data terakhir >30 hari lalu. Analisis diblokir.” CTA disabled. |
| **Edge 4** (freshness 8–30) | Badge kuning di header: “Stale · 12 hari lalu”. Form tetap bisa submit. |

**Micro-copy per elemen:**

| Elemen | Copy |
|---|---|
| Page title | `Pilih metrik dan rentang waktu` |
| Label metric | `Metric` |
| Helper metric | `{description}` (dari `metric_allowlist`) |
| Label range | `Time range` |
| Placeholder range start | `YYYY-MM-DD` |
| Helper range | `Min 90 hari · Max 365 hari` |
| Label granularity | `Granularity` |
| Value granularity | `Day (fixed di v1)` |
| CTA | `Analyze →` |
| CTA loading | `Analyze →` (tetap, ikon spinner) |
| Error range | `Min 90 hari` / `Max 365 hari` |
| Error `/metrics` | `Gagal memuat daftar metrik.` |
| Retry button | `Coba lagi` |
| Banner freshness block | `Data terakhir >30 hari lalu. Analisis diblokir.` |

---

### 14.3 Halaman 2 — Step 2: Analyze

**Tujuan:** memberi feedback bahwa sistem sedang memproses; auto-unlock ke Step 3.

| State | Konten |
|---|---|
| **Default** | (tidak ada — Step 2 selalu dalam loading setelah masuk) |
| **Loading** | Judul: “Menganalisis…”. Checklist 3 item: `Validasi input` (done), `Query MetricRollup` (active), `Menghitung Baseline & Anomaly` (pending). Progress bar indeterminate. |
| **Success** | Auto-transition ke Step 3 (<200ms). Tidak ada konten yang tampil. |
| **Error `400 INVALID_METRIC`** | Judul: “Analisis gagal”. Pesan: “Metrik tidak dikenal.” CTA: `Kembali ke Input`. |
| **Error `400 INVALID_RANGE`** | Pesan: “Rentang tidak valid. Min 90, max 365 hari.” CTA: `Kembali ke Input`. |
| **Error `400 NO_DATA`** | Pesan: “Tidak ada data di rentang ini.” CTA: `Kembali ke Input`. |
| **Error `423 FRESHNESS_BLOCK`** | Pesan: “Data terlalu lama (>30 hari). Analisis diblokir.” CTA: `Kembali ke Input`. |
| **Error `500`** | Pesan: “Terjadi kesalahan server.” CTA: `Coba lagi` + `Kembali ke Input`. |
| **Error timeout** | Pesan: “Analisis timeout. Coba lagi.” CTA: `Coba lagi` + `Kembali ke Input`. |
| **Error network** | Pesan: “Tidak dapat terhubung ke server.” CTA: `Coba lagi`. |
| **Edge: user refresh** | URL state memulihkan Step 1; Step 2 tidak di-resume (analisis dianggap tidak ada). |

**Micro-copy:**

| Elemen | Copy |
|---|---|
| Page title | `Menganalisis…` |
| Checklist item 1 | `Validasi input` |
| Checklist item 2 | `Query MetricRollup` |
| Checklist item 3 | `Menghitung Baseline & Anomaly` |
| Error title | `Analisis gagal` |
| Retry button | `Coba lagi` |
| Back button | `Kembali ke Input` |

---

### 14.4 Halaman 3 — Step 3: Visual

**Tujuan:** user melihat chart + `Anomaly` + `Baseline` dan bisa share/reset.

| State | Konten |
|---|---|
| **Default** | Header hasil: `{metric_name}` · `{time_range}` · `{n} buckets`. Ringkasan: `Baseline median {median} · p95 {p95} · {n} Anomaly`. Chart line. AnomalyList. Tombol `Salin URL` + `Analisis lain`. |
| **Loading** | (tidak ada — Step 3 hanya muncul setelah sukses) |
| **Empty** (tidak ada Anomaly) | Chart tetap tampil. AnomalyList: `Tidak ada Anomaly pada rentang ini.` |
| **Error** | (tidak ada — error terjadi di Step 2) |
| **Success** | Chart + AnomalyList + header lengkap. |
| **Edge 1** (bucket gap) | Chart line putus; tooltip `no data`. |
| **Edge 2** (Narration null) | NarrationPanel tidak tampil. Tidak ada placeholder. |
| **Edge 3** (Narration rate-limit) | Sama seperti Edge 2 (silent). |
| **Edge 4** (Anomaly di boundary) | Marker tampil di ujung chart; tooltip tetap muncul. |
| **Edge 5** (hanya 1 Anomaly) | AnomalyList berisi 1 item; judul `Anomaly (1)`. |
| **Edge 6** (URL di-share, dibuka user lain) | State dipulihkan; chart terender ulang; badge `Dataset Sampel` tetap tampil. |

**Micro-copy:**

| Elemen | Copy |
|---|---|
| Header result | `{metric_name}` · `{time_range}` · `{n} buckets` |
| Ringkasan baseline | `Baseline median {median} · p95 {p95} · {n} Anomaly` |
| Tooltip — label | `Value`, `Baseline median`, `Baseline p95`, `Rule`, `Sample` |
| Tooltip — rule | `{rule}` (mono) |
| AnomalyList title | `Anomaly ({n})` |
| AnomalyList item | `{tanggal}` · `{value}` · `{rule}` · `baseline {baseline}` |
| AnomalyList empty | `Tidak ada Anomaly pada rentang ini.` |
| Narration panel title | `Narration` |
| Copy URL | `Salin URL` |
| New analysis | `Analisis lain` |
| Toast copy URL | `URL disalin ke clipboard` |
| Toast reset | `Analisis direset` |

---

### 14.5 Halaman Global — Header & Footer

| Elemen | Copy | State |
|---|---|---|
| Logo text | `Historical Metric Viewer` | selalu |
| Badge dataset | `Dataset Sampel` | selalu, tidak bisa ditutup |
| Badge dataset tooltip | `Data seed untuk demo, bukan data produksi.` | hover/focus |
| Freshness — ok | `Fresh · {n} hari lalu` | hijau |
| Freshness — warn | `Stale · {n} hari lalu` | kuning |
| Freshness — block | `Blocked · {n} hari lalu` | merah |
| Footer | `Sumber data: rollup.metrics_daily · Dataset Sampel` | selalu |

---

## 15. User Flow — eksplisit (dengan decision points)

### 15.1 Flow diagram (teks)

```text
[Entry: user buka app]
        │
        ▼
[Step 1: Input]
  ├─ /metrics loading ──► skeleton
  ├─ /metrics error ───► alert + Retry ──► (retry) /metrics
  ├─ /metrics empty ───► alert "Belum ada metrik"
  ├─ freshness >30 ────► banner block, CTA disabled
  └─ /metrics ok ─────► dropdown terisi
        │
        ▼
  [User pilih Metric] ──► helper description tampil
        │
        ▼
  [User pilih Time range]
  ├─ <90 hari ──► inline error "Min 90 hari", CTA disabled
  ├─ >365 hari ─► inline error "Max 365 hari", CTA disabled
  └─ valid ────► CTA "Analyze →" aktif
        │
        ▼
  [User klik Analyze]
        │
        ▼
[Step 2: Analyze] (terkunci sampai step 1 valid)
  ├─ POST /analyze
  │     ├─ 200 ──────────────► auto-unlock Step 3 (<200ms)
  │     ├─ 400 INVALID_METRIC ► error + Kembali
  │     ├─ 400 INVALID_RANGE ─► error + Kembali
  │     ├─ 400 NO_DATA ───────► error + Kembali
  │     ├─ 423 FRESHNESS ─────► error + Kembali
  │     ├─ 500 ───────────────► error + Retry / Kembali
  │     ├─ timeout ───────────► error + Retry / Kembali
  │     └─ network error ─────► error + Retry
        │
        ▼
[Step 3: Visual]
  ├─ Anomaly ada ─────► chart + AnomalyList
  ├─ Anomaly kosong ──► chart + empty state
  ├─ bucket gap ──────► line putus + tooltip "no data"
  └─ Narration null ──► NarrationPanel tidak tampil
        │
        ├─ [Salin URL] ──► toast "URL disalin"
        ├─ [Analisis lain] ─► reset ke Step 1 + toast "Analisis direset"
        └─ [Refresh URL] ───► state dipulihkan, Step 3 terender ulang
```

### 15.2 Entry points

| Entry | Behavior |
|---|---|
| User buka `/` | Step 1, form kosong, `Dataset Sampel` badge tampil |
| User buka URL dengan query params (`?metric_name=...&time_range_start=...&time_range_end=...`) | Validasi params → auto-jalankan `POST /analyze` → Step 3 |
| User refresh di Step 3 | URL state memulihkan hasil (tidak re-analyze jika `query_log_id` masih valid) |
| User refresh di Step 2 | Kembali ke Step 1 (analisis tidak di-resume) |
| User klik `Analisis lain` | Reset ke Step 1, URL params dibersihkan |

### 15.3 Decision points (yang harus diukur)

| # | Decision point | Pertanyaan yang dijawab | Sinyal |
|---|---|---|---|
| DP1 | Step 1 → pilih metric | Apakah user menemukan metrik yang dicari? | waktu sampai metric dipilih |
| DP2 | Step 1 → pilih range | Apakah user memahami batas 90/365? | jumlah validasi error range |
| DP3 | Step 1 → klik Analyze | Apakah CTA jelas? | waktu dari range valid → klik |
| DP4 | Step 2 → tunggu | Apakah user sabar menunggu? | abandonment di Step 2 |
| DP5 | Step 2 error → Retry atau Kembali | Apakah error recoverable? | retry rate vs back rate |
| DP6 | Step 3 → lihat chart | Apakah aha tercapai? | time-to-first-chart-view |
| DP7 | Step 3 → Salin URL | Apakah user mau share? | copy rate |
| DP8 | Step 3 → Analisis lain | Apakah user mau analisis metrik lain? | repeat rate |

### 15.4 Failure recovery paths

| Kegagalan | Path pemulihan | Waktu maks |
|---|---|---|
| `/metrics` gagal | `Retry` → `/metrics` | 1 klik |
| Range invalid | koreksi input → CTA aktif | 1 edit |
| `POST /analyze` 500 | `Retry` → `POST /analyze` ulang | 1 klik |
| `POST /analyze` timeout | `Retry` | 1 klik |
| Freshness block | (tidak ada recovery di UI; user harus tunggu data segar) | — |
| Network error | `Retry` | 1 klik |
| Step 2 error → Kembali | Step 1 dengan state sebelumnya dipertahankan | 1 klik |

**Aturan:** setiap error harus punya **minimal 1 tombol recovery** kecuali `FRESHNESS_BLOCK` (by design tidak recoverable di UI).

---

## 16. Monitoring Kenyamanan Pengguna — rencana pengukuran

### 16.1 Prinsip

- **Tidak mengukur data mentah**: tidak ada `metric_name` di event (bisa sensitif), tidak ada `raw_query`, tidak ada PII.
- **Mengukur perilaku, bukan identitas**: event bersifat agregat, tanpa `user_id` kecuali sesi anonim (`session_id` random).
- **Tidak ada event tanpa tujuan**: setiap event harus menjawab satu decision point (DP1–DP8).
- **Bisa dimatikan**: semua analytics behind feature flag `analytics_enabled`; default `false` di demo lokal.

### 16.2 Analytics events (minimal set, 12 events)

| # | Event | Properties | Trigger | Menjawab |
|---|---|---|---|---|
| E1 | `page_view` | `step` (1/2/3) | render halaman | funnel entry |
| E2 | `metrics_loaded` | `count`, `duration_ms`, `ok` | `/metrics` selesai | DP1 |
| E3 | `metric_selected` | `duration_since_page_view_ms` | user pilih metric | DP1 |
| E4 | `range_changed` | `duration_days`, `valid` | user ubah range | DP2 |
| E5 | `range_validation_error` | `error_code` (`min_90` / `max_365`) | validasi gagal | DP2 |
| E6 | `analyze_clicked` | `duration_since_range_valid_ms` | klik Analyze | DP3 |
| E7 | `analyze_succeeded` | `duration_ms`, `anomaly_count`, `bucket_count` | `POST /analyze` 200 | DP4, DP6 |
| E8 | `analyze_failed` | `error_code`, `duration_ms` | `POST /analyze` non-200 | DP5 |
| E9 | `analyze_retried` | `error_code_before` | klik Retry | DP5 |
| E10 | `chart_rendered` | `time_to_render_ms` | chart selesai render | DP6 |
| E11 | `url_copied` | — | klik Salin URL | DP7 |
| E12 | `new_analysis_clicked` | `from_step` | klik Analisis lain | DP8 |

**Yang tidak diukur (dan alasannya):**

| Tidak diukur | Alasan |
|---|---|
| `metric_name` | Bisa sensitif (nama tabel internal) |
| `raw_query` | Tidak ada SQL bebas di v1; tidak relevan |
| `user_id` / email | Privasi; tidak perlu untuk comfort measurement |
| Mouse movement / heatmap | Overkill untuk v1; tidak ada tools |
| Scroll depth | Halaman pendek; tidak bermakna |
| `time_on_page` tanpa aksi | Bisa menyesatkan (user idle) |

### 16.3 Funnel utama (5 tahap)

```text
[1] page_view (step 1)
        │  conversion: metrics_loaded ok
        ▼
[2] metric_selected
        │  conversion: range valid
        ▼
[3] analyze_clicked
        │  conversion: analyze_succeeded
        ▼
[4] analyze_succeeded
        │  conversion: chart_rendered
        ▼
[5] chart_rendered  ← "aha tercapai"
```

**Metrik funnel:**

| Metrik | Formula | Target (hipotesis, belum baseline) |
|---|---|---|
| Funnel drop Step 1 → Analyze | `analyze_clicked / page_view` | >70% |
| Funnel drop Analyze → Succeeded | `analyze_succeeded / analyze_clicked` | >90% |
| Funnel drop Succeeded → Chart | `chart_rendered / analyze_succeeded` | >99% |
| Time-to-first-chart | median `chart_rendered.time_to_render_ms` + waktu dari `page_view` | <30 dtk |
| Retry rate | `analyze_retried / analyze_failed` | >60% (user mau mencoba lagi) |
| Back rate setelah error | `(analyze_failed - analyze_retried) / analyze_failed` | <30% |
| Repeat rate | `new_analysis_clicked / chart_rendered` | >20% |

### 16.4 Comfort signals (sinyal kenyamanan)

| Sinyal | Definisi | Threshold | Interpretasi |
|---|---|---|---|
| **Time-to-first-chart** | `page_view` → `chart_rendered` | median <30 dtk | Cepat = nyaman |
| **Rage clicks** | ≥3 klik dalam 1 dtk pada elemen sama | count = 0 | Ada = user frustrasi |
| **Validation error rate** | `range_validation_error / range_changed` | <10% | Tinggi = helper tidak jelas |
| **Abandonment di Step 2** | `page_view step 2` tanpa `analyze_succeeded` | <10% | Tinggi = loading terlalu lama |
| **Retry rate** | `analyze_retried / analyze_failed` | >60% | Rendah = error tidak recoverable |
| **Back rate** | Kembali ke Step 1 setelah error | <30% | Tinggi = error menakutkan |
| **Copy URL rate** | `url_copied / chart_rendered` | >10% | Tinggi = hasil dianggap berguna |
| **Repeat analysis rate** | `new_analysis_clicked / chart_rendered` | >20% | Tinggi = user mau pakai lagi |

### 16.5 Qualitative signal (1 pertanyaan setelah aha)

Setelah `chart_rendered` pertama kali per sesi, tampilkan **1 pertanyaan** (opsional, bisa ditutup, tidak blocking):

> “Apakah grafik ini membantu Anda melihat pola 90 hari?”  
> [ Ya ] [ Tidak ] [ Nanti saja ]

- Event: `feedback_aha` dengan property `answer` (`yes` / `no` / `later`)
- Tidak ada free text di v1
- Tidak muncul lagi di sesi yang sama
- Tidak blocking (bisa ditutup tanpa jawab)

**Ini sinyal kenyamanan paling langsung** — tapi hanya 1 pertanyaan, bukan survey.

### 16.6 Instrumentation plan

| Layer | Implementasi | Catatan |
|---|---|---|
| Frontend event | `track(event, props)` wrapper | Bisa di-stub (no-op) jika flag off |
| Transport | `POST /api/v1/events` (batch) atau `navigator.sendBeacon` | Batch 10 event atau 5 detik |
| Backend | `demo.analytics_event` table (writable) | Schema sama dengan `demo.*` (ADR-007) |
| Query | SQL sederhana untuk funnel (v1) | Tidak butuh BI tool |
| Privacy | `session_id` random per tab; tidak ada `user_id` | Bisa di-reset user |

**Aturan:**
- Semua event **wajib** punya `session_id` + `timestamp` + `event_name`
- Event gagal kirim **tidak boleh** mengganggu UX (fire-and-forget)
- Event **tidak boleh** memblokir render chart
- Flag `analytics_enabled` default `false`; di demo lokal tidak ada event terkirim

### 16.7 Yang harus diukur **sebelum** klaim “user nyaman”

| # | Pertanyaan | Cara ukur | Status baseline |
|---|---|---|---|
| M1 | Apakah user mencapai aha <30 dtk? | median time-to-first-chart | **belum ada** |
| M2 | Apakah user mengerti batas 90/365? | validation error rate | **belum ada** |
| M3 | Apakah user mau share hasil? | copy URL rate | **belum ada** |
| M4 | Apakah user mau analisis lagi? | repeat rate | **belum ada** |
| M5 | Apakah grafik dianggap membantu? | feedback_aha `yes` rate | **belum ada** |

**Semua angka di Bab 16 adalah hipotesis target, bukan hasil.** Wajib diukur dengan `N ≥ 5` sesi SRE sebelum klaim “nyaman” atau “mudah”.

### 16.8 Yang **tidak** boleh diklaim dari monitoring

| Klaim | Alasan |
|---|---|
| “User nyaman” tanpa `N ≥ 5` sesi | Sampel terlalu kecil |
| “UX berhasil” tanpa baseline | Tidak ada pembanding |
| “Funnel 90%” dari 1 sesi | Bukan statistik |
| “Time-to-chart <30 dtk” dari 1 run | Bukan median |

---

## Ringkasan gap yang ditutup di respons ini

| Gap | Ditutup di |
|---|---|
| Content per halaman per state lengkap | Bab 14 |
| User flow eksplisit + decision points + recovery | Bab 15 |
| Monitoring kenyamanan pengguna | Bab 16 |
| Analytics events | Bab 16.2 |
| Funnel + comfort signals | Bab 16.3–16.4 |
| Qualitative signal | Bab 16.5 |
| Instrumentation + privacy | Bab 16.6 |
| Syarat sebelum klaim “nyaman” | Bab 16.7–16.8 |

## Yang masih belum

- **Instrumentasi aktual** (kode `track()` belum ditulis)
- **Tabel `demo.analytics_event`** (belum masuk data model backend — perlu ADR baru atau tambahan di ADR-007)
- **Baseline `N ≥ 5` sesi SRE** (belum ada; butuh pilot)
- **Screenshot/mockup** per halaman (belum ada; perlu Figma atau render)

## Keputusan yang perlu Anda konfirmasi

| # | Default | Efek |
|---|---|---|
| C1 | 12 events (E1–E12) | Tambah/kurang = update Bab 16.2 |
| C2 | `analytics_enabled` default `false` | Aktifkan di demo = ADR baru |
| C3 | Feedback 1 pertanyaan setelah aha | Ganti/hapus = update Bab 16.5 |
| C4 | Tidak ada `metric_name` di event | Buka = perlu review privasi |
| C5 | `demo.analytics_event` sebagai tabel baru | Gabung ke `query_log` = alternatif |

Kalau Anda setuju C1–C5, saya bisa lanjut ke **tiket frontend terisolasi** (T15–T26) yang mencakup Bab 14–16 — atau langsung ke **implementasi komponen** jika tiket backend sudah dieksekusi.
