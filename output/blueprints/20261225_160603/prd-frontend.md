# PRD Frontend — Historical Metric Viewer v1

> **Fase:** 4e (Frontend Spec) · **Bergantung pada:** `glossary.mmd`, ADR-001 s/d ADR-012, Spec Backend (Fase 4b)
> **Prinsip:** setiap string UI memakai istilah glossary; setiap klaim mengikuti tabel *Klaim Aman*; setiap state (loading/empty/error) didefinisikan; tidak ada tombol `Run Report` terpisah (ADR-003).

---

## 1. Prinsip UI/UX (7 aturan yang tidak boleh dilanggar)

| # | Prinsip | Konsekuensi |
|---|---|---|
| P1 | **Satu alur ajaib** — Input → Analyze → Visual, tanpa navigasi bebas | Tidak ada sidebar menu; tidak ada tab; tidak ada breadcrumb multi-level |
| P2 | **Locked-step** — langkah berikutnya terkunci sampai langkah sebelumnya valid | Step 2 tidak bisa diklik sebelum Step 1 valid |
| P3 | **Aha <30 detik** — pilih `Metric` + `TimeRange` → grafik terender | Tidak ada halaman onboarding; tidak ada modal konfigurasi |
| P4 | **Jujur label** — setiap angka bisa ditelusuri ke `demo.query_log` / `demo.anomaly_result` | Setiap chart punya tooltip sumber; badge `Dataset Sampel` selalu tampil |
| P5 | **Freshness selalu terlihat** — badge hijau/kuning/merah di header | User tidak perlu mencari “kapan data terakhir?” |
| P6 | **Anomaly = rule-based** — tooltip selalu menyebut `rule` | Tidak ada label “AI mendeteksi”; narasi Gemini = `Narration` terpisah, opsional |
| P7 | **Accessible by default** — kontras, focus ring, keyboard nav, reduced motion | WCAG 2.1 AA minimum; `prefers-reduced-motion` dihormati |

---

## 2. Design System Foundation

### 2.1 Design Tokens (CSS variables, bukan hardcoded)

```css
/* ---- Color: Neutral ---- */
--color-bg:            #F8FAFC;   /* slate-50  */
--color-surface:       #FFFFFF;
--color-surface-alt:   #F1F5F9;   /* slate-100 */
--color-border:        #E2E8F0;   /* slate-200 */
--color-border-strong: #CBD5E1;   /* slate-300 */

/* ---- Color: Text ---- */
--color-text:          #0F172A;   /* slate-900 */
--color-text-muted:    #475569;   /* slate-600 */
--color-text-faint:    #94A3B8;   /* slate-400 */

/* ---- Color: Brand (single accent) ---- */
--color-primary:       #2563EB;   /* blue-600  */
--color-primary-hover: #1D4ED8;   /* blue-700  */
--color-primary-soft:  #DBEAFE;   /* blue-100  */

/* ---- Color: Semantic ---- */
--color-success:       #16A34A;   /* green-600 */
--color-success-soft:  #DCFCE7;   /* green-100 */
--color-warning:       #D97706;   /* amber-600 */
--color-warning-soft:  #FEF3C7;   /* amber-100 */
--color-danger:        #DC2626;   /* red-600   */
--color-danger-soft:   #FEE2E2;   /* red-100   */
--color-anomaly:       #DC2626;   /* sama dengan danger */

/* ---- Typography ---- */
--font-sans: "Inter", system-ui, -apple-system, sans-serif;
--font-mono: "JetBrains Mono", ui-monospace, monospace;

--text-xs:   12px;  --leading-xs:   16px;
--text-sm:   14px;  --leading-sm:   20px;
--text-base: 16px;  --leading-base: 24px;
--text-lg:   18px;  --leading-lg:   28px;
--text-xl:   20px;  --leading-xl:   28px;
--text-2xl:  24px;  --leading-2xl:  32px;

--weight-regular: 400;
--weight-medium:  500;
--weight-semibold:600;
--weight-bold:    700;

/* ---- Spacing (4px base) ---- */
--space-1: 4px;  --space-2: 8px;  --space-3: 12px;
--space-4: 16px; --space-5: 20px; --space-6: 24px;
--space-8: 32px; --space-10: 40px; --space-12: 48px;

/* ---- Radius ---- */
--radius-sm: 4px;  --radius-md: 8px;
--radius-lg: 12px; --radius-full: 9999px;

/* ---- Shadow ---- */
--shadow-sm: 0 1px 2px rgb(15 23 42 / 0.05);
--shadow-md: 0 4px 6px rgb(15 23 42 / 0.07);
--shadow-lg: 0 10px 15px rgb(15 23 42 / 0.10);
--shadow-focus: 0 0 0 3px rgb(37 99 235 / 0.35);

/* ---- Motion ---- */
--duration-fast:   120ms;
--duration-normal: 200ms;
--duration-slow:   320ms;
--ease-out:   cubic-bezier(0.16, 1, 0.3, 1);
--ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
```

**Aturan token:** tidak ada warna/font/spacing hardcoded di komponen; semua lewat token. Token baru = ADR baru.

### 2.2 Dark mode (v1.1, ditunda)

v1 hanya light mode. Token sudah disiapkan (`--color-*`); dark mode = override `:root[data-theme="dark"]` di v1.1. **Tidak dikerjakan di v1** (ADR baru jika naik).

### 2.3 Typography scale

| Peran | Token | Penggunaan |
|---|---|---|
| Display | `--text-2xl` + bold | Judul halaman (satu per layar) |
| Heading | `--text-xl` + semibold | Judul section (`Input`, `Analyze`, `Visual`) |
| Body | `--text-base` + regular | Teks utama |
| Label | `--text-sm` + medium | Label form, tombol sekunder |
| Caption | `--text-xs` + regular | Tooltip, badge, metadata |
| Mono | `--text-sm` + mono | `metric_name`, `rule`, angka di tooltip |

### 2.4 Grid & breakpoints

| Breakpoint | Lebar | Layout |
|---|---|---|
| `sm` | <640px | 1 kolom; wizard vertikal; chart full-width |
| `md` | 640–1024px | 1 kolom; container max 720px |
| `lg` | 1024–1280px | 2 kolom di Step 1 (form kiri, preview kanan) |
| `xl` | ≥1280px | Container max 1200px; chart lebih tinggi |

**Container:** max-width 1200px, padding horizontal `--space-6` (mobile) / `--space-8` (desktop).

---

## 3. Layout Planning — 3 Step Wizard

### 3.1 Struktur global

```text
┌──────────────────────────────────────────────────────────────┐
│  Header                                                       │
│  [Logo] Historical Metric Viewer     [Dataset Sampel] [Freshness] │
├──────────────────────────────────────────────────────────────┤
│  Stepper (3 langkah, locked)                                  │
│  ● 1 Input  ────  ○ 2 Analyze  ────  ○ 3 Visual              │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  Konten langkah aktif (hanya satu yang tampil)               │
│                                                               │
├──────────────────────────────────────────────────────────────┤
│  Footer (minimal: sumber data + link glossary)               │
└──────────────────────────────────────────────────────────────┘
```

**Header wajib memuat:**
- Logo + nama aplikasi (kiri)
- Badge `Dataset Sampel` (selalu tampil, tidak bisa ditutup) — ADR-005
- `Freshness` badge (hijau/kuning/merah) — F5
- Tidak ada menu navigasi (P1)

**Stepper wajib:**
- 3 node: `Input`, `Analyze`, `Visual`
- Node terkunci = abu-abu, tidak bisa diklik, `aria-disabled="true"`
- Node aktif = biru, `aria-current="step"`
- Node selesai = hijau + ikon check
- Auto-unlock setelah validasi (P2, ADR-003)
- Tidak ada tombol `Run Report` terpisah — tombol di Step 1 = `Analyze` (satu-satunya CTA)

### 3.2 Step 1 — Input

```text
┌──────────────────────────────────────────────┐
│  Pilih metrik dan rentang waktu              │
│                                               │
│  Metric                                       │
│  [ cpu_usage              ▼ ]                 │
│  Deskripsi: Penggunaan CPU rata-rata        │
│                                               │
│  Time range                                   │
│  [ 2025-09-01 ]  →  [ 2025-12-30 ]           │
│  Min 90 hari · Max 365 hari                  │
│                                               │
│  Granularity: Day (fixed di v1)              │
│                                               │
│                        [ Analyze → ]          │
└──────────────────────────────────────────────┘
```

**Komponen:**
- `Select` (Metric) — options dari `GET /api/v1/metrics`
- `DateRangePicker` (Time range) — validasi min 90 / max 365 hari di klien + server
- `StaticField` (Granularity) — teks “Day (fixed di v1)”, bukan dropdown
- `Button` primary `Analyze →` — disabled sampai Metric + Time range valid
- Helper text di bawah range: “Min 90 hari · Max 365 hari”
- **Tidak ada** SQL textarea; **tidak ada** field bebas (ADR-002)

**State Step 1:**

| State | Tampilan |
|---|---|
| Default | Form kosong; tombol `Analyze` disabled |
| Metric dipilih, range valid | Tombol `Analyze` aktif |
| Range <90 hari | Helper text merah “Min 90 hari”; tombol disabled |
| Range >365 hari | Helper text merah “Max 365 hari”; tombol disabled |
| `/metrics` gagal | Inline alert: “Gagal memuat daftar metrik. Coba lagi.” + tombol `Retry` |
| Freshness >30 hari | Banner kuning di atas form: “Data terakhir >30 hari lalu. Analisis diblokir.” + tombol `Analyze` disabled |

### 3.3 Step 2 — Analyze (terkunci sampai Step 1 valid)

```text
┌──────────────────────────────────────────────┐
│  Menganalisis…                                │
│                                               │
│  ✓ Validasi input                             │
│  ✓ Query MetricRollup                         │
│  ◐ Menghitung Baseline & Anomaly              │
│                                               │
│  [progress bar indeterminate]                 │
└──────────────────────────────────────────────┘
```

**Komponen:**
- `ProgressChecklist` — 3 item, masing-masing `pending` / `active` / `done` / `failed`
- `ProgressBar` indeterminate (karena `POST /analyze` sinkron, tidak ada progress granular dari server)
- Tidak ada tombol cancel di v1 (timeout 10 detik; setelah itu error state)

**Aturan:**
- Step 2 **tidak bisa** diakses sebelum Step 1 valid (P2, ADR-003)
- Setelah `POST /analyze` sukses → auto-unlock Step 3 (P3)
- Jika gagal → error state + tombol `Kembali ke Input`

**State Step 2:**

| State | Tampilan |
|---|---|
| Loading | Checklist + indeterminate bar |
| Sukses | Auto-transition ke Step 3 (<200ms) |
| `400 INVALID_METRIC` | Error: “Metrik tidak dikenal.” + `Kembali` |
| `400 INVALID_RANGE` | Error: “Rentang tidak valid.” + `Kembali` |
| `400 NO_DATA` | Error: “Tidak ada data di rentang ini.” + `Kembali` |
| `423 FRESHNESS_BLOCK` | Error: “Data terlalu lama (>30 hari).” + `Kembali` |
| `500` / timeout | Error: “Analisis gagal. Coba lagi.” + `Retry` + `Kembali` |

### 3.4 Step 3 — Visual (hasil)

```text
┌──────────────────────────────────────────────────────────────┐
│  cpu_usage · 2025-09-01 → 2025-12-30 · 121 buckets           │
│  Baseline median 41% · p95 78% · 3 Anomaly                   │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  [ Line chart 90 hari, marker Anomaly merah ]                │
│                                                               │
├──────────────────────────────────────────────────────────────┤
│  Anomaly (3)                                                  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ 2025-10-12 · 92% · p95_exceeded · baseline 78%          │  │
│  │ 2025-11-03 · 88% · stddev_2x · baseline median 41%      │  │
│  │ 2025-11-27 · 95% · p95_exceeded · baseline 78%          │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  [Narration (opsional, jika Gemini aktif)]                    │
│                                                               │
│  [ Salin URL ]  [ Analisis lain ]                             │
└──────────────────────────────────────────────────────────────┘
```

**Komponen:**
- `ResultHeader` — `metric_name` (mono), `TimeRange`, jumlah `Bucket`, `Baseline` median/p95, jumlah `Anomaly`
- `LineChart` — sumbu X tanggal, sumbu Y `avg_value`, line + marker `Anomaly` merah, tooltip
- `AnomalyList` — daftar `Anomaly` dengan `bucket_start`, `value`, `rule`, `baseline`
- `NarrationPanel` — hanya jika Gemini aktif; jika null → tidak tampil
- `CopyUrlButton` — menyalin URL state (F6)
- `NewAnalysisButton` — reset ke Step 1

**Tooltip chart wajib memuat:**
- `bucket_start` (tanggal)
- `value` (`avg_value`)
- `baseline_median`
- `baseline_p95`
- `rule` (jika `Anomaly`)
- `sample_count` (jika tersedia)

**State Step 3:**

| State | Tampilan |
|---|---|
| Sukses dengan Anomaly | Chart + AnomalyList + header lengkap |
| Sukses tanpa Anomaly | Chart + empty state di AnomalyList: “Tidak ada Anomaly pada rentang ini.” |
| Bucket gap | Chart line putus + tooltip “no data” |
| Narration null | NarrationPanel tidak tampil; tidak ada placeholder |
| Narration rate-limit | NarrationPanel tidak tampil + tidak ada error (silent fallback) |

---

## 4. Icon Library

**Pilihan: `lucide-react`** (MIT, tree-shakeable, konsisten dengan Tailwind, 1.000+ ikon).

**Alasan:**
- Ringan (hanya ikon yang di-import)
- Gaya konsisten (stroke 1.5–2px)
- Aksesibel (`aria-hidden` default, bisa diberi `aria-label`)
- Tidak ada dependency runtime

**Ikon yang dipakai di v1 (minimal set, ~12 ikon):**

| Ikon | Penggunaan | Ukuran |
|---|---|---|
| `Database` | Logo / header | 20px |
| `Calendar` | Label Time range | 16px |
| `ChevronDown` | Select dropdown | 16px |
| `ArrowRight` | Tombol `Analyze →` | 16px |
| `Check` | Stepper selesai, checklist done | 16px |
| `Lock` | Stepper terkunci | 16px |
| `Loader2` (spin) | Progress active | 16px |
| `AlertTriangle` | Anomaly marker, warning | 16px |
| `AlertCircle` | Error alert | 16px |
| `Info` | Helper text, tooltip | 16px |
| `Copy` | Copy URL | 16px |
| `RefreshCw` | Retry / New analysis | 16px |
| `Activity` | Freshness badge | 16px |

**Aturan ikon:**
- Ikon dekoratif: `aria-hidden="true"`
- Ikon fungsional (tombol icon-only): wajib `aria-label`
- Tidak ada emoji di UI
- Tidak ada custom SVG kecuali logo

---

## 5. Animation & Motion

**Prinsip:** motion untuk **feedback**, bukan dekorasi. Semua animasi menghormati `prefers-reduced-motion`.

### 5.1 Motion tokens

| Nama | Durasi | Easing | Penggunaan |
|---|---|---|---|
| `fade-in` | 120ms | `--ease-out` | Tooltip, alert muncul |
| `slide-up` | 200ms | `--ease-out` | Step transition, toast |
| `scale-in` | 200ms | `--ease-out` | Modal (jika ada) |
| `pulse` | 1.5s loop | `--ease-in-out` | Loading indicator |
| `spin` | 1s loop | linear | `Loader2` |

### 5.2 Animasi per komponen

| Komponen | Animasi | Catatan |
|---|---|---|
| Stepper node unlock | `fade-in` + warna transisi 200ms | Tidak ada bounce |
| Step transition | `slide-up` 200ms | Hanya saat maju, bukan mundur |
| Chart render | `fade-in` 320ms | Tidak ada animasi line draw (bisa menipu persepsi waktu) |
| Anomaly marker | `scale-in` 200ms stagger 50ms | Maks 5 marker di-stagger; sisanya langsung |
| Tooltip | `fade-in` 120ms | Tidak ada delay |
| Alert/toast | `slide-up` 200ms | Auto-dismiss 5 detik |
| Button hover | background 120ms | Tidak ada scale |
| Focus ring | instant | Tidak ada animasi (aksesibilitas) |

### 5.3 `prefers-reduced-motion`

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

**Aturan:** tidak ada animasi yang **wajib** untuk memahami UI. Jika animasi dimatikan, semua state tetap jelas.

---

## 6. Component Library (state lengkap)

### 6.1 Button

| Varian | Penggunaan | State |
|---|---|---|
| `primary` | `Analyze →`, `Retry` | default, hover, active, disabled, loading |
| `secondary` | `Kembali`, `New analysis` | default, hover, active, disabled |
| `ghost` | `Copy URL`, icon-only | default, hover, active |

**Aturan:**
- Loading state: ikon `Loader2` spin + teks tetap (tidak berubah jadi “Loading…”)
- Disabled: opacity 0.5, `cursor-not-allowed`, `aria-disabled="true"`
- Focus: `--shadow-focus` (3px blue ring)

### 6.2 Select (Metric)

- Native `<select>` di v1 (aksesibilitas gratis, mobile-friendly)
- Label di atas, helper text di bawah
- Error state: border merah + helper text merah
- Tidak ada custom dropdown di v1 (menghindari complexity)

### 6.3 DateRangePicker

- Dua input `date` native (`<input type="date">`)
- Validasi klien: min 90 hari, max 365 hari
- Validasi server: sama (defense in depth)
- Error inline di bawah input

### 6.4 Badge

| Varian | Warna | Penggunaan |
|---|---|---|
| `dataset` | abu-abu netral | `Dataset Sampel` (selalu tampil) |
| `freshness-ok` | hijau | Freshness ≤7 hari |
| `freshness-warn` | kuning | Freshness 8–30 hari |
| `freshness-block` | merah | Freshness >30 hari |
| `anomaly` | merah | Jumlah `Anomaly` di header |

### 6.5 Alert (inline)

| Varian | Penggunaan |
|---|---|
| `info` | Helper text penting |
| `warning` | Freshness warning, range warning |
| `error` | Error state, validasi gagal |
| `success` | (jarang; tidak dipakai di v1) |

**Struktur:** ikon + judul (opsional) + deskripsi + aksi (opsional). Tidak ada alert yang auto-dismiss jika berisi error.

### 6.6 Toast (pop)

**Kapan dipakai:** hanya untuk feedback non-blocking (mis. `Copy URL` sukses).

**Aturan:**
- Posisi: bottom-center (mobile) / bottom-right (desktop)
- Auto-dismiss 5 detik
- Tidak ada toast untuk error (error = inline alert, bukan toast)
- Maks 1 toast aktif pada satu waktu
- `role="status"` + `aria-live="polite"`

**Toast yang dipakai di v1:**
- `URL disalin ke clipboard` (setelah `Copy URL`)
- `Analisis direset` (setelah `New analysis`)

### 6.7 Modal / Dialog

**v1: tidak ada modal.** Semua konfirmasi = inline. Jika nanti butuh konfirmasi destruktif, baru tambah modal (ADR baru).

### 6.8 Tooltip

- Muncul di hover + focus (keyboard)
- `role="tooltip"`, `aria-describedby`
- Delay 0ms (langsung)
- Konten: teks + angka (mono untuk angka)
- Tidak ada tooltip yang berisi link/interaktif

### 6.9 Chart (LineChart)

- Library: **Recharts** (React-friendly, aksesibel, ringan) — atau `visx` jika butuh custom
- Sumbu X: tanggal (format `DD MMM`, locale `id-ID`)
- Sumbu Y: nilai `avg_value` (unit sesuai metrik)
- Line: `--color-primary`, stroke 2px
- Marker `Anomaly`: circle merah, radius 4px, `aria-label` berisi rule
- Gap: line putus (bukan interpolasi)
- Legend: hanya jika >1 seri (v1: 1 seri, tidak perlu legend)
- Aksesibilitas: `role="img"` + `aria-label` ringkasan; tabel data tersembunyi (`sr-only`) untuk screen reader

### 6.10 ProgressChecklist (Step 2)

- 3 item: `Validasi input`, `Query MetricRollup`, `Menghitung Baseline & Anomaly`
- State per item: `pending` (abu), `active` (biru + spin), `done` (hijau + check), `failed` (merah + alert)
- Tidak ada animasi stagger (langsung tampil)

### 6.11 Stepper

- 3 node horizontal (desktop) / vertikal (mobile)
- Node: circle + label
- State: `locked` (abu + lock icon), `active` (biru + `aria-current`), `done` (hijau + check)
- Konektor: garis antar node, warna mengikuti state
- Keyboard: tidak bisa fokus ke node `locked`; node `active`/`done` bisa fokus (jika nanti bisa diklik)

---

## 7. Pop & Alert Essensial (daftar lengkap)

| # | Kapan | Tipe | Konten | Aksi |
|---|---|---|---|---|
| A1 | `Dataset Sampel` selalu tampil di header | Badge | “Dataset Sampel” | Tooltip: “Data seed untuk demo, bukan data produksi.” |
| A2 | Freshness ≤7 hari | Badge hijau | “Fresh · 2 hari lalu” | Tooltip: tanggal terakhir bucket |
| A3 | Freshness 8–30 hari | Badge kuning | “Stale · 12 hari lalu” | Tooltip: “Data mungkin tidak terbaru.” |
| A4 | Freshness >30 hari | Badge merah + banner di Step 1 | “Blocked · 45 hari lalu” | Banner: “Data terlalu lama. Analisis diblokir.” Tombol `Analyze` disabled |
| A5 | Range <90 hari | Inline error di bawah DateRangePicker | “Min 90 hari” | — |
| A6 | Range >365 hari | Inline error | “Max 365 hari” | — |
| A7 | `/metrics` gagal | Inline alert di Step 1 | “Gagal memuat daftar metrik.” | Tombol `Retry` |
| A8 | `POST /analyze` gagal (400/423/500) | Inline alert di Step 2 | Pesan sesuai error code | `Retry` / `Kembali` |
| A9 | Sukses `Copy URL` | Toast | “URL disalin ke clipboard” | — |
| A10 | Sukses `New analysis` | Toast | “Analisis direset” | — |
| A11 | Tidak ada `Anomaly` | Empty state di AnomalyList | “Tidak ada Anomaly pada rentang ini.” | — |
| A12 | Bucket gap di chart | Tooltip “no data” | — | — |
| A13 | Narration null / rate-limit | (tidak ada alert; silent) | — | — |
| A14 | Gemini aktif tapi gagal | (tidak ada alert; NarrationPanel tidak tampil) | — | — |

**Aturan alert:**
- Alert error **tidak** auto-dismiss
- Alert warning boleh di-dismiss (kecuali Freshness >30 hari — tidak bisa di-dismiss)
- `Dataset Sampel` badge **tidak bisa** di-dismiss (P4, ADR-005)
- Tidak ada alert yang menutupi konten (semua inline, bukan overlay)

---

## 8. Content Planning per Halaman

### 8.1 Header (global)

| Elemen | Konten | Catatan |
|---|---|---|
| Logo | Ikon `Database` + “Historical Metric Viewer” | Nama kerja; bisa diganti |
| Badge `Dataset Sampel` | “Dataset Sampel” | Selalu tampil, tidak bisa ditutup |
| Freshness badge | “Fresh · 2 hari lalu” | Dinamis dari `GET /health` |

### 8.2 Step 1 — Input

| Elemen | Konten |
|---|---|
| Judul | “Pilih metrik dan rentang waktu” |
| Label Metric | “Metric” |
| Helper Metric | Deskripsi dari `metric_allowlist.description` |
| Label Time range | “Time range” |
| Helper Time range | “Min 90 hari · Max 365 hari” |
| Label Granularity | “Granularity” |
| Nilai Granularity | “Day (fixed di v1)” |
| Tombol CTA | “Analyze →” |
| Error range | “Min 90 hari” / “Max 365 hari” |
| Banner freshness block | “Data terakhir >30 hari lalu. Analisis diblokir.” |

### 8.3 Step 2 — Analyze

| Elemen | Konten |
|---|---|
| Judul | “Menganalisis…” |
| Checklist item 1 | “Validasi input” |
| Checklist item 2 | “Query MetricRollup” |
| Checklist item 3 | “Menghitung Baseline & Anomaly” |
| Error generik | “Analisis gagal. Coba lagi.” |
| Tombol error | “Retry” / “Kembali ke Input” |

### 8.4 Step 3 — Visual

| Elemen | Konten |
|---|---|
| Judul hasil | `{metric_name}` (mono) + `{time_range}` + `{n} buckets` |
| Ringkasan baseline | “Baseline median {median} · p95 {p95} · {n} Anomaly” |
| Judul chart | (tidak ada; chart langsung) |
| Tooltip chart | `{tanggal}` · `{value}` · baseline median `{median}` · baseline p95 `{p95}` · rule `{rule}` · sample `{sample_count}` |
| Judul AnomalyList | “Anomaly ({n})” |
| Item Anomaly | `{tanggal}` · `{value}` · `{rule}` · baseline `{baseline}` |
| Empty AnomalyList | “Tidak ada Anomaly pada rentang ini.” |
| NarrationPanel | (hanya jika ada narasi) “Narration” + teks |
| Tombol | “Salin URL” · “Analisis lain” |

### 8.5 Empty states (semua)

| State | Konten |
|---|---|
| `/metrics` kosong | “Belum ada metrik di allowlist.” |
| `/metrics` gagal | “Gagal memuat daftar metrik.” + `Retry` |
| `POST /analyze` `NO_DATA` | “Tidak ada data di rentang ini.” + `Kembali` |
| Chart tanpa Anomaly | “Tidak ada Anomaly pada rentang ini.” |
| Bucket gap | Tooltip “no data” |
| Narration null | (tidak ada placeholder; panel tidak tampil) |

### 8.6 Error states (semua)

| Kode | Pesan UI | Aksi |
|---|---|---|
| `400 INVALID_METRIC` | “Metrik tidak dikenal.” | `Kembali` |
| `400 INVALID_RANGE` | “Rentang tidak valid. Min 90, max 365 hari.” | `Kembali` |
| `400 NO_DATA` | “Tidak ada data di rentang ini.” | `Kembali` |
| `423 FRESHNESS_BLOCK` | “Data terlalu lama (>30 hari). Analisis diblokir.” | `Kembali` |
| `500` | “Terjadi kesalahan server.” | `Retry` |
| Timeout | “Analisis timeout. Coba lagi.” | `Retry` |
| Network | “Tidak dapat terhubung ke server.” | `Retry` |

---

## 9. Micro-copy & Tone of Voice

| Prinsip | Contoh benar | Contoh salah |
|---|---|---|
| Jujur | “Dataset Sampel” | “Data historis” |
| Spesifik | “Baseline median 41%” | “Normal sekitar 41%” |
| Tanpa jargon AI | “Anomaly (rule: p95_exceeded)” | “AI mendeteksi anomali” |
| Tanpa klaim | “Data terakhir 2 hari lalu” | “Data real-time” |
| Singkat | “Min 90 hari” | “Rentang waktu minimal adalah 90 hari” |
| Aktif | “Pilih metrik” | “Metrik harus dipilih” |

**Kata yang dilarang di UI v1:**
- “real-time”, “live”, “production”, “AI-powered”, “smart”, “insight”, “root cause”, “corruption”
- “Normal”, “typical” (gunakan `Baseline median` / `Baseline p95`)
- “Spike”, “outlier” (gunakan `Anomaly`)

---

## 10. Accessibility (WCAG 2.1 AA minimum)

| Kriteria | Implementasi |
|---|---|
| Kontras teks | ≥4.5:1 (body), ≥3:1 (large text) — dicek dengan token |
| Kontras UI | ≥3:1 untuk border, ikon, focus ring |
| Keyboard nav | Semua interaktif bisa diakses Tab; urutan logis; focus visible |
| Focus ring | `--shadow-focus` 3px; tidak dihapus |
| ARIA | `aria-current="step"`, `aria-disabled`, `aria-live` untuk toast, `role="tooltip"`, `role="img"` untuk chart |
| Screen reader | Tabel data chart tersembunyi (`sr-only`) dengan ringkasan |
| Reduced motion | `prefers-reduced-motion` dihormati |
| Form label | Setiap input punya `<label for>` eksplisit |
| Error | Diumumkan via `aria-live="polite"` + terhubung via `aria-describedby` |
| Bahasa | `lang="id"` di `<html>` |

---

## 11. Testing Checklist UI (sebelum PR dianggap done — ADR-011)

- [ ] Step 2 tidak bisa diakses sebelum Step 1 valid
- [ ] Auto-unlock Step 2 → Step 3 setelah `POST /analyze` sukses
- [ ] Badge `Dataset Sampel` selalu tampil, tidak bisa ditutup
- [ ] Freshness badge berubah warna sesuai threshold 7/30 hari
- [ ] Range <90 dan >365 ditolak di klien dan server
- [ ] Chart menampilkan gap (line putus) untuk bucket kosong
- [ ] Tooltip chart memuat `value`, `baseline_median`, `baseline_p95`, `rule`, `sample_count`
- [ ] AnomalyList kosong menampilkan empty state
- [ ] Error `423` menampilkan banner dan menonaktifkan `Analyze`
- [ ] `Copy URL` menyalin URL state dan menampilkan toast
- [ ] Refresh URL memulihkan Step 3 dengan hasil yang sama
- [ ] Keyboard nav: Tab melalui seluruh form, focus visible
- [ ] `prefers-reduced-motion`: tidak ada animasi yang menghalangi
- [ ] Screen reader: chart punya `aria-label` + tabel `sr-only`
- [ ] Tidak ada kata terlarang (Bab 9) di UI
- [ ] Tidak ada komentar kode >3 baris tanpa ADR

---

## 12. Yang di-cut dari frontend v1 (jangan bocor)

- Dark mode (v1.1)
- Sidebar/navigasi bebas (P1)
- Modal/dialog (Bab 6.7)
- Ekspor CSV/PDF (ADR-009)
- Multi-metrik overlay
- Threshold anomaly yang bisa diubah user
- Onboarding tour
- Bahasa toggle (satu bahasa: Indonesia; Inggris ditunda)
- Custom dropdown / combobox
- Animasi line draw di chart

---

## 13. File & struktur frontend (untuk implementasi)

```text
frontend/
  src/
    app/
      layout.tsx           # Header + Stepper + container
      page.tsx             # Wizard orchestrator (state: step 1/2/3)
    components/
      ui/                  # Button, Badge, Alert, Toast, Select, Tooltip, Stepper
      wizard/
        StepInput.tsx
        StepAnalyze.tsx
        StepVisual.tsx
      chart/
        LineChart.tsx
        AnomalyList.tsx
      layout/
        Header.tsx
        FreshnessBadge.tsx
    lib/
      api.ts               # fetch wrappers
      tokens.css           # design tokens
      glossary.ts          # string constants (istilah glossary)
    hooks/
      useMetrics.ts
      useAnalyze.ts
      useFreshness.ts
      useUrlState.ts
```

**Aturan struktur:**
- String UI **tidak** hardcoded di komponen; ambil dari `glossary.ts` (satu sumber istilah)
- Token **tidak** hardcoded; semua dari `tokens.css`
- Setiap komponen `ui/` punya state lengkap (default/hover/active/disabled/loading/error)
- Tidak ada komponen yang menangani >1 tanggung jawab

