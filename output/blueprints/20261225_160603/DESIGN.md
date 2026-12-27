---
name: Historical Metric Viewer
description: Viewer metrik historis satu alur terkunci dengan grafik, Baseline, dan Anomaly rule-based dari MetricRollup (Dataset Sampel).
colors:
  primary: "#2563EB"
  primary-hover: "#1D4ED8"
  primary-soft: "#DBEAFE"
  primary-on-soft: "#1E40AF"
  neutral-bg: "#F8FAFC"
  surface: "#FFFFFF"
  surface-alt: "#F1F5F9"
  border: "#E2E8F0"
  border-strong: "#CBD5E1"
  text: "#0F172A"
  text-muted: "#475569"
  text-faint: "#94A3B8"
  success: "#16A34A"
  success-soft: "#DCFCE7"
  success-on-soft: "#14532D"
  warning: "#D97706"
  warning-soft: "#FEF3C7"
  warning-on-soft: "#92400E"
  danger: "#DC2626"
  danger-soft: "#FEE2E2"
  danger-on-soft: "#991B1B"
typography:
  display:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: "32px"
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: "28px"
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: "28px"
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: "24px"
  label:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: "20px"
  caption:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "16px"
  mono:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "20px"
rounded:
  sm: "4px"
  md: "8px"
  lg: "12px"
  full: "9999px"
spacing:
  1: "4px"
  2: "8px"
  3: "12px"
  4: "16px"
  5: "20px"
  6: "24px"
  8: "32px"
  10: "40px"
  12: "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "8px 20px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "8px 20px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "8px 20px"
  button-ghost:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary-on-soft}"
    rounded: "{rounded.md}"
    padding: "8px 20px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: "32px"
  input-control:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "12px 12px"
---

# Design System: Historical Metric Viewer

## Overview
**Creative North Star: "Instrumen Investigasi Terkunci"**

Antarmuka ini dirancang untuk SRE yang sedang menjalankan investigasi insiden di bawah tekanan waktu: satu alur lurus dari Input ke Visual tanpa cabang navigasi, di mana setiap angka dapat ditelusuri kembali ke `MetricRollup` dan aturan deterministik. Ketegangan visualnya berasal dari presisi, bukan dekorasi—permukaan terang, garis batas tipis, dan satu aksen biru yang hanya muncul pada aksi dan data utama.

Penolakan visual yang mengikat: tanpa sidebar, tab, breadcrumb, modal, dropdown kustom, ekspor, animasi gambar garis grafik, klaim produksi/real-time, dan tanpa warna aksen kedua. Seluruh token berasal dari `frontend/src/lib/tokens.css`; tidak ada warna, font, atau spacing hardcoded di komponen.

**Key Characteristics:**
- Satu aksen (`#2563EB`) di atas netral slate terang; semantik hijau/kuning/merah hanya untuk Freshness dan Anomaly.
- Tipografi Inter untuk antarmuka, JetBrains Mono untuk `metric_name`, tanggal, `rule`, dan angka terukur.
- Wizard 3 node terkunci yang membuka otomatis setelah validasi, tanpa tombol `Run Report` terpisah.
- Label `Dataset Sampel` permanen dan tooltip sumber di setiap hasil.

## Colors
Palet netral sejuk dengan satu aksen biru dan tiga status semantik yang selalu disertai teks serta ikon, bukan warna saja.

### Primary
- **Investigation Blue** (`#2563EB`): CTA utama, garis grafik, node aktif, fokus; hover `#1D4ED8`, soft `#DBEAFE`, teks di atas soft `#1E40AF`.

### Neutral
- **Slate Ground** (`#F8FAFC`): latar halaman.
- **Surface** (`#FFFFFF`): kartu, header, stepper, footer.
- **Surface Alt** (`#F1F5F9`): panel pratinjau, field statis, empty state, badge `Dataset Sampel`.
- **Border** (`#E2E8F0`) dan **Border Strong** (`#CBD5E1`): hairline pemisah dan border input.
- **Ink** (`#0F172A`) dan **Muted Ink** (`#475569`): teks utama dan sekunder; `--color-text-faint` (`#94A3B8`) hanya untuk elemen dekoratif, bukan teks yang harus dibaca.

### Semantic
- **Fresh / Done** (`#16A34A` pada `#DCFCE7`, teks `#14532D`): Freshness ≤7 hari dan node selesai.
- **Stale** (`#D97706` pada `#FEF3C7`, teks `#92400E`): Freshness 8–30 hari.
- **Blocked / Anomaly** (`#DC2626` pada `#FEE2E2`, teks `#991B1B`): Freshness >30 hari, marker Anomaly, alert error.

**The Honest Status Rule.** Setiap status semantik membawa ikon *dan* kata status (`Fresh`, `Stale`, `Blocked`, `Anomaly`); warna tidak pernah menjadi satu-satunya pembeda.

**The Soft-Surface Contrast Rule.** Teks di atas latar semantik lembut memakai turunan gelap per hue (`#1E40AF`, `#14532D`, `#92400E`, `#991B1B`) agar kontras tetap ≥4.5:1.

## Typography
Inter (self-host, subset latin) untuk membaca dan mengambil keputusan cepat; JetBrains Mono (self-host, subset latin) dicadangkan untuk data yang bisa ditelusuri, bukan kostum teknis.

### Hierarchy
- **Display** (24px / 32px, 700, tracking -0.02em): satu judul per langkah.
- **Headline** (20px / 28px, 600, tracking -0.01em): judul section hasil.
- **Title** (18px / 28px, 600, tracking -0.02em): nama aplikasi di header.
- **Body** (16px / 24px, 400): narasi dan ringkasan.
- **Label** (14px / 20px, 500): label form, tombol, item checklist.
- **Caption** (12px / 16px, 400): helper, badge, tooltip, metadata.
- **Mono** (14px / 20px): `metric_name`, `bucket_start`, `rule`, angka pada tooltip dan tabel screen-reader; `tabular-nums` aktif.

## Layout
Container maksimum 720px pada <1024px dan 1200px pada ≥1024px, dengan padding horizontal 24px (mobile) / 32px (desktop). Konten vertikal memakai ritme 4px: grup field rapat (8–12px), antar field 24px, di atas judul lebih longgar daripada di bawahnya.

- `<640px` (sm): satu kolom, stepper vertikal dengan konektor di bawah lingkaran node, chart 320px.
- `640–1024px` (md): satu kolom, input tanggal berdampingan, container 720px.
- `1024–1280px` (lg): Step 1 dua kolom (form 1.35fr, pratinjau 0.85fr).
- `≥1280px` (xl): chart 420px.

## Elevation & Depth
Kedalaman bersifat struktural dan rendah: kartu diangkat satu tingkat dari ground, tooltip/toast dua tingkat. Bayangan selalu ber-offset lembut, tanpa halo berwarna atau offset keras.

**Shadow Vocabulary:** `--shadow-sm: 0 1px 2px rgb(15 23 42 / 0.05)` (kartu); `--shadow-md: 0 4px 6px rgb(15 23 42 / 0.07)` (tooltip); `--shadow-lg: 0 10px 15px rgb(15 23 42 / 0.10)` (toast); `--shadow-focus: 0 0 0 3px rgb(37 99 235 / 0.35)` (fokus instan, tanpa animasi).

## Shapes
Radius konsisten dengan hierarki: `4px` untuk fokus dan elemen kecil, `8px` untuk input, tombol, alert, dan badge persegi, `12px` untuk kartu dan panel pratinjau, `9999px` untuk badge dan lingkaran node stepper. Border 1px memisahkan permukaan tanpa garis tebal.

## Components
- **Button:** tiga varian (`primary`, `secondary`, `ghost`), tinggi minimum 40px, radius 8px, hover perubahan background 120ms tanpa scale; disabled `opacity: 0.5` + `cursor: not-allowed` + `aria-disabled`; loading menampilkan `Loader2` spin dengan teks yang tidak berubah.
- **Select & DateRangePicker:** kontrol native dengan `<label>` eksplisit, helper/error di bawah terhubung via `aria-describedby`, error memakai border `#DC2626` dan teks `#991B1B`; fokus memakai `--shadow-focus`.
- **Badge:** pill 12px medium; `Dataset Sampel` abu-abu netral permanen; Freshness dan Anomaly memakai pasangan soft/on-soft di atas.
- **Alert & Toast:** alert inline (info/warning/error) dengan ikon + deskripsi + aksi opsional, error tidak auto-dismiss; toast hanya untuk umpan balik non-blocking (`Salin URL`, `Analisis lain`), maks satu, auto-dismiss 5 detik, `role="status"`.
- **Stepper:** tiga node (`Input`, `Analyze`, `Visual`); terkunci abu-abu dengan ikon `Lock` dan tidak dapat difokuskan, aktif biru dengan `aria-current="step"`, selesai hijau dengan ikon `Check`; konektor mengikuti state.
- **LineChart (signature):** garis `#2563EB` 2px, `connectNulls={false}` agar bucket gap memutus garis, marker Anomaly lingkaran merah radius 4px yang dapat difokuskan dengan keyboard, tooltip hover + panel fokus memuat `bucket_start`, `avg_value`, `baseline_median`, `baseline_p95`, `rule`, `sample_count`, serta tabel `sr-only` untuk pembaca layar. Tidak ada animasi draw garis; kartu chart hanya fade-in 320ms.
- **AnomalyList:** baris padat dengan ikon `AlertTriangle`, tanggal/value mono, badge `rule`, dan baseline; empty state teks jelas tanpa placeholder tambahan.

## Do's and Don'ts
### Do:
- **Do** ambil seluruh warna, font, spacing, radius, dan shadow dari variabel di `frontend/src/lib/tokens.css`.
- **Do** tampilkan badge `Dataset Sampel` di header pada setiap state tanpa tombol tutup.
- **Do** sertakan ikon dan teks status pada Freshness serta sebut `rule` di setiap tooltip Anomaly.
- **Do** hormati `prefers-reduced-motion` dan jaga fokus keyboard terlihat dengan `--shadow-focus`.

### Don't:
- **Don't** menambahkan sidebar, tab, breadcrumb, modal, dropdown kustom, atau tombol `Run Report` terpisah.
- **Don't** memakai kata terlarang (`real-time`, `live`, `production`, `AI-powered`, `smart`, `insight`, `root cause`, `spike`, `outlier`, `normal`, `typical`) di string UI.
- **Don't** menginterpolasi lintasan grafik melewati bucket gap atau menganimasikan draw garis.
- **Don't** memakai `--color-text-faint` untuk teks yang wajib dibaca atau warna semantik murni sebagai teks di atas soft surface.
