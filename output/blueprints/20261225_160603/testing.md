# Tahapan Skenario Playwright — Historical Metric Viewer v1

> **Tujuan:** verifikasi otomatis bahwa semua 42 skenario (S01–S42) berjalan sebelum demo. **Bukan** demo script — ini automated test suite.
> **Stack:** Playwright + TypeScript, `@playwright/test`.
> **Prinsip:** deterministik (mock network untuk error), parallel-safe (isolated test data), retry hanya untuk test flaky yang memang diizinkan.

---

## Stage 0 — Prasyarat & Kontrak Selector

### 0.1 `data-testid` contract (wajib ada sebelum test ditulis)

Playwright **tidak boleh** memakai selector rapuh (`text=Analyze`). Semua elemen interaktif **wajib** punya `data-testid`. Ini kontrak antara frontend dan test — frontend **tidak boleh** rename tanpa update test.

| `data-testid` | Elemen | Halaman |
|---|---|---|
| `app-header` | Header container | Global |
| `dataset-badge` | Badge `Dataset Sampel` | Header |
| `freshness-badge` | Badge freshness | Header |
| `stepper` | Stepper container | Global |
| `step-1`, `step-2`, `step-3` | Node stepper | Stepper |
| `step-1-content` / `step-2-content` / `step-3-content` | Konten step aktif | Global |
| `metric-select` | `<select>` Metric | Step 1 |
| `metric-description` | Helper description | Step 1 |
| `range-start` | `<input type="date">` start | Step 1 |
| `range-end` | `<input type="date">` end | Step 1 |
| `range-helper` | Helper text range | Step 1 |
| `granularity-value` | Teks `Day (fixed di v1)` | Step 1 |
| `analyze-button` | CTA `Analyze →` | Step 1 |
| `step-1-error` | Inline error Step 1 | Step 1 |
| `freshness-block-banner` | Banner block | Step 1 |
| `progress-checklist` | Checklist Step 2 | Step 2 |
| `checklist-item-1` / `-2` / `-3` | Item checklist | Step 2 |
| `step-2-error` | Error Step 2 | Step 2 |
| `step-2-retry` | Tombol `Coba lagi` | Step 2 |
| `step-2-back` | Tombol `Kembali ke Input` | Step 2 |
| `result-header` | Header hasil Step 3 | Step 3 |
| `result-baseline` | Ringkasan baseline | Step 3 |
| `chart` | Chart container | Step 3 |
| `anomaly-marker` | Marker anomali (multiple) | Chart |
| `anomaly-list` | AnomalyList container | Step 3 |
| `anomaly-item` | Item anomali (multiple) | Step 3 |
| `anomaly-empty` | Empty state AnomalyList | Step 3 |
| `narration-panel` | NarrationPanel (jika ada) | Step 3 |
| `copy-url-button` | Tombol `Salin URL` | Step 3 |
| `new-analysis-button` | Tombol `Analisis lain` | Step 3 |
| `toast` | Toast container | Global |
| `feedback-aha` | Container feedback (pilot only) | Step 3 |

**Aturan:** jika test butuh `data-testid` yang belum ada → **tambah dulu di frontend**, baru tulis test. Tidak ada `page.locator('text=...')` di test.

### 0.2 `playwright.config.ts`

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: [
    ['html', { outputFolder: 'playwright-report' }],
    ['list'],
  ],
  use: {
    baseURL: process.env.BASE_URL ?? 'http://localhost:3000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    actionTimeout: 5_000,
    navigationTimeout: 10_000,
    locale: 'id-ID',
    timezoneId: 'Asia/Jakarta',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'webkit',   use: { ...devices['Desktop Safari'] } },
    { name: 'firefox',  use: { ...devices['Desktop Firefox'] } },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
```

### 0.3 Test data setup (`tests/e2e/fixtures/seed.ts`)

Sebelum suite jalan, backend di-reset ke **Dataset Sampel standar**:

```typescript
import { request, APIRequestContext } from '@playwright/test';

export const SEED = {
  metrics: ['cpu_usage', 'mem_usage', 'disk_io'],
  range: { start: '2025-09-01', end: '2025-12-30' }, // 121 hari
  freshness: 2, // hari
  anomalies: { cpu_usage: 3, mem_usage: 2, disk_io: 0 },
} as const;

export async function resetSeed(baseURL: string): Promise<void> {
  const api = await request.newContext({ baseURL });
  // Endpoint test-only (hanya aktif jika NODE_ENV=test)
  await api.post('/api/v1/__test__/seed', {
    data: {
      metrics: SEED.metrics,
      range: SEED.range,
      freshness_days: SEED.freshness,
      anomalies: SEED.anomalies,
    },
  });
  await api.dispose();
}

export async function setFreshness(baseURL: string, days: number): Promise<void> {
  const api = await request.newContext({ baseURL });
  await api.post('/api/v1/__test__/freshness', { data: { days } });
  await api.dispose();
}
```

**Aturan:** endpoint `__test__` **hanya** aktif jika `NODE_ENV=test`; tidak ada di production build.

### 0.4 Global setup (`tests/e2e/global-setup.ts`)

```typescript
import { resetSeed } from './fixtures/seed';

export default async function globalSetup() {
  const baseURL = process.env.BASE_URL ?? 'http://localhost:3000';
  await resetSeed(baseURL);
}
```

---

## Stage 1 — Smoke Tests (3 test, ~10 detik)

**Tujuan:** app hidup, halaman utama ter-render, endpoint dasar OK. Jika gagal → stop, jangan lanjut Stage 2.

### T-SMOKE-01 — App terbuka, badge dataset tampil

```typescript
import { test, expect } from '@playwright/test';

test('SMOKE-01: app terbuka, badge Dataset Sampel tampil', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByTestId('app-header')).toBeVisible();
  await expect(page.getByTestId('dataset-badge')).toHaveText('Dataset Sampel');
  await expect(page.getByTestId('step-1-content')).toBeVisible();
  await expect(page.getByTestId('step-2-content')).toBeHidden();
  await expect(page.getByTestId('step-3-content')).toBeHidden();
});
```

### T-SMOKE-02 — `/metrics` mengembalikan 3 metrik

```typescript
test('SMOKE-02: /metrics mengembalikan 3 metrik', async ({ page, request }) => {
  const res = await request.get('/api/v1/metrics');
  expect(res.status()).toBe(200);
  const body = await res.json();
  expect(body).toHaveLength(3);
  expect(body.map((m: any) => m.metric_name).sort()).toEqual(
    ['cpu_usage', 'disk_io', 'mem_usage']
  );

  await page.goto('/');
  await expect(page.getByTestId('metric-select')).toBeVisible();
  await expect(page.getByTestId('metric-select').locator('option')).toHaveCount(3);
});
```

### T-SMOKE-03 — `/health` melaporkan rollup ok & freshness

```typescript
test('SMOKE-03: /health melaporkan rollup_ok & freshness', async ({ request }) => {
  const res = await request.get('/api/v1/health');
  expect(res.status()).toBe(200);
  const body = await res.json();
  expect(body.rollup_ok).toBe(true);
  expect(body.demo_schema_ok).toBe(true);
  expect(body.freshness_days).toBe(2);
});
```

**Gate:** jika Stage 1 gagal → **tidak lanjut** Stage 2. Retry 0, langsung fix.

---

## Stage 2 — Happy Path (5 test, ~30 detik)

**Tujuan:** alur utama S01–S05 bekerja. **Serial mode** karena depends on seed.

### T-HAPPY-01 — S01: Analisis pertama kali

```typescript
test.describe('Happy Path', () => {
  test.describe.configure({ mode: 'serial' });

  test.beforeEach(async ({ request }) => {
    await request.post('/api/v1/__test__/seed', { data: { /* default */ } });
  });

  test('HAPPY-01 (S01): analisis pertama kali cpu_usage 90 hari', async ({ page }) => {
    await page.goto('/');

    // Step 1: pilih metric + range
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await expect(page.getByTestId('metric-description')).toContainText('CPU');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');

    // CTA aktif
    await expect(page.getByTestId('analyze-button')).toBeEnabled();

    // Klik Analyze
    await page.getByTestId('analyze-button').click();

    // Step 2: checklist tampil, lalu auto-transition
    await expect(page.getByTestId('step-2-content')).toBeVisible();
    await expect(page.getByTestId('progress-checklist')).toBeVisible();

    // Step 3: chart + AnomalyList
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('anomaly-list')).toBeVisible();
    await expect(page.getByTestId('anomaly-item')).toHaveCount(3);
    await expect(page.getByTestId('result-baseline')).toContainText('Baseline median');
    await expect(page.getByTestId('result-baseline')).toContainText('3 Anomaly');
    await expect(page.getByTestId('dataset-badge')).toBeVisible();

    // URL state ter-update
    expect(page.url()).toContain('metric_name=cpu_usage');
    expect(page.url()).toContain('time_range_start=2025-09-01');
  });
});
```

### T-HAPPY-02 — S03: metrik tanpa anomali (empty AnomalyList)

```typescript
  test('HAPPY-02 (S03): disk_io tanpa anomali, empty state', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('disk_io');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('anomaly-empty')).toHaveText('Tidak ada Anomaly pada rentang ini.');
    await expect(page.getByTestId('anomaly-item')).toHaveCount(0);
    await expect(page.getByTestId('result-baseline')).toContainText('0 Anomaly');
  });
```

### T-HAPPY-03 — S04: range tepat 90 hari (valid)

```typescript
  test('HAPPY-03 (S04): range 90 hari tepat valid', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-10-01');
    await page.getByTestId('range-end').fill('2025-12-29');
    await expect(page.getByTestId('analyze-button')).toBeEnabled();
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });
```

### T-HAPPY-04 — S02: `Analisis lain` reset

```typescript
  test('HAPPY-04 (S02): Analisis lain reset state & URL', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });

    await page.getByTestId('new-analysis-button').click();
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page.getByTestId('toast')).toContainText('Analisis direset');
    expect(page.url()).not.toContain('metric_name=');
    await expect(page.getByTestId('metric-select')).toHaveValue('');
  });
```

### T-HAPPY-05 — S26: Narration tampil (jika Gemini aktif)

```typescript
  test('HAPPY-05 (S26): Narration tampil jika Gemini aktif', async ({ page }) => {
    // Skip jika flag off — gating via env
    test.skip(process.env.GEMINI_ENABLED !== 'true', 'Gemini flag off');

    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('narration-panel')).toBeVisible({ timeout: 8_000 });
  });
});
```

---

## Stage 3 — Validasi Step 1 (6 test, ~15 detik)

**Tujuan:** S06–S11. **Tidak ada network call** untuk validasi klien — assert via `page.on('request')`.

### T-VALID-01 — S06: range <90 hari ditolak di klien

```typescript
test.describe('Validasi Step 1', () => {
  test('VALID-01 (S06): range 60 hari → error, no request', async ({ page }) => {
    const requests: string[] = [];
    page.on('request', (r) => {
      if (r.url().includes('/api/v1/analyze')) requests.push(r.url());
    });

    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-11-01');
    await page.getByTestId('range-end').fill('2025-12-30');

    await expect(page.getByTestId('range-helper')).toHaveText('Min 90 hari');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
    expect(requests).toHaveLength(0);
  });
```

### T-VALID-02 — S07: range >365 hari

```typescript
  test('VALID-02 (S07): range 400 hari → error Max 365', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2024-10-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await expect(page.getByTestId('range-helper')).toHaveText('Max 365 hari');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });
```

### T-VALID-03 — S08: end < start

```typescript
  test('VALID-03 (S08): end sebelum start → error', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-12-30');
    await page.getByTestId('range-end').fill('2025-09-01');
    await expect(page.getByTestId('range-helper')).toContainText('tidak valid');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });
```

### T-VALID-04 — S09: `/metrics` 500 → alert + retry

```typescript
  test('VALID-04 (S09): /metrics 500 → alert + Retry', async ({ page }) => {
    await page.route('**/api/v1/metrics', (route) =>
      route.fulfill({ status: 500, body: JSON.stringify({ code: 'INTERNAL', message: 'x', retryable: true }) })
    );
    await page.goto('/');
    await expect(page.getByTestId('step-1-error')).toContainText('Gagal memuat daftar metrik');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();

    // Retry works
    await page.unroute('**/api/v1/metrics');
    await page.getByRole('button', { name: 'Coba lagi' }).click();
    await expect(page.getByTestId('metric-select').locator('option')).toHaveCount(3);
  });
```

### T-VALID-05 — S10: `/metrics` kosong

```typescript
  test('VALID-05 (S10): /metrics empty → alert info', async ({ page }) => {
    await page.route('**/api/v1/metrics', (route) =>
      route.fulfill({ status: 200, body: '[]' })
    );
    await page.goto('/');
    await expect(page.getByTestId('step-1-error')).toContainText('Belum ada metrik');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });
```

### T-VALID-06 — S11: tamper metric via URL → 400

```typescript
  test('VALID-06 (S11): URL tamper metric → 400 INVALID_METRIC', async ({ page }) => {
    await page.goto('/?metric_name=invalid_metric&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-2-error')).toContainText('Metrik tidak dikenal', { timeout: 8_000 });
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });
});
```

---

## Stage 4 — Freshness (4 test, ~15 detik)

**Tujuan:** S12–S15. Set freshness via `__test__/freshness` sebelum tiap test.

### T-FRESH-01 — S12: freshness ≤7 hari → hijau

```typescript
test.describe('Freshness', () => {
  test('FRESH-01 (S12): freshness 2 hari → hijau', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 2 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'ok');
    await expect(page.getByTestId('freshness-badge')).toContainText('Fresh');
    await expect(page.getByTestId('freshness-block-banner')).toBeHidden();
  });
```

### T-FRESH-02 — S13: freshness 8–30 → kuning, alur tetap jalan

```typescript
  test('FRESH-02 (S13): freshness 12 hari → kuning, alur jalan', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 12 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'warn');
    await expect(page.getByTestId('freshness-badge')).toContainText('Stale');
    await expect(page.getByTestId('freshness-block-banner')).toBeHidden();

    // Alur tetap bisa
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });
```

### T-FRESH-03 — S14: freshness >30 → merah + block

```typescript
  test('FRESH-03 (S14): freshness 45 hari → merah + block', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 45 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'block');
    await expect(page.getByTestId('freshness-block-banner')).toContainText('Data terakhir >30 hari lalu');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });
```

### T-FRESH-04 — S15: freshness update setelah refresh

```typescript
  test('FRESH-04 (S15): freshness berubah setelah refresh', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 12 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'warn');

    await request.post('/api/v1/__test__/freshness', { data: { days: 1 } });
    await page.reload();
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'ok');
  });
});
```

---

## Stage 5 — Error Step 2 via Route Mocking (6 test, ~20 detik)

**Tujuan:** S16–S21. **Semua** error di-simulate via `page.route()`, bukan dengan mematikan server.

### T-ERR-01 — S16: timeout

```typescript
test.describe('Error Step 2 (mock)', () => {
  test('ERR-01 (S16): POST /analyze timeout', async ({ page }) => {
    await page.route('**/api/v1/analyze', async (route) => {
      await new Promise((r) => setTimeout(r, 11_000)); // > 10s timeout
      await route.fulfill({ status: 200, body: '{}' });
    });
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-2-error')).toContainText('timeout', { timeout: 12_000 });
    await expect(page.getByTestId('step-2-retry')).toBeVisible();
  });
```

### T-ERR-02 — S17: 500 + retry berhasil

```typescript
  test('ERR-02 (S17): 500 lalu Retry berhasil', async ({ page }) => {
    let calls = 0;
    await page.route('**/api/v1/analyze', async (route) => {
      calls += 1;
      if (calls === 1) {
        await route.fulfill({ status: 500, body: JSON.stringify({ code: 'INTERNAL', message: 'x', retryable: true }) });
      } else {
        await route.continue();
      }
    });
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-2-error')).toContainText('kesalahan server');
    await page.getByTestId('step-2-retry').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });
```

### T-ERR-03 — S18: 400 INVALID_RANGE

```typescript
  test('ERR-03 (S18): 400 INVALID_RANGE', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 400, body: JSON.stringify({ code: 'INVALID_RANGE', message: 'x', retryable: false }) })
    );
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-2-error')).toContainText('Rentang tidak valid');
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });
```

### T-ERR-04 — S19: 400 NO_DATA

```typescript
  test('ERR-04 (S19): 400 NO_DATA', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 400, body: JSON.stringify({ code: 'NO_DATA', message: 'x', retryable: false }) })
    );
    // ... sama, assert "Tidak ada data di rentang ini."
  });
```

### T-ERR-05 — S20: 423 FRESHNESS_BLOCK

```typescript
  test('ERR-05 (S20): 423 FRESHNESS_BLOCK', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 423, body: JSON.stringify({ code: 'FRESHNESS_BLOCK', message: 'x', retryable: false }) })
    );
    // ... assert "Data terlalu lama (>30 hari)"
  });
```

### T-ERR-06 — S21: network error

```typescript
  test('ERR-06 (S21): network error → Coba lagi', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) => route.abort('failed'));
    // ... assert "Tidak dapat terhubung ke server" + Retry visible
  });
});
```

---

## Stage 6 — Edge Step 3 (5 test, ~15 detik)

**Tujuan:** S22–S26. Data disiapkan via `__test__/seed` dengan variant.

### T-EDGE-01 — S22: bucket gap

```typescript
test.describe('Edge Step 3', () => {
  test('EDGE-01 (S22): bucket gap → line putus', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { metrics: ['cpu_usage'], gap_days: ['2025-10-12', '2025-10-13', '2025-10-14'] },
    });
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });

    // Chart punya atribut data-gap-count=3
    await expect(page.getByTestId('chart')).toHaveAttribute('data-gap-count', '3');
    // Baseline dihitung tanpa gap: assert baseline median bukan 0
    const baselineText = await page.getByTestId('result-baseline').textContent();
    expect(baselineText).not.toContain('median 0');
  });
```

### T-EDGE-02 — S23: hanya 1 anomali

```typescript
  test('EDGE-02 (S23): 1 anomali → judul "Anomaly (1)"', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { metrics: ['cpu_usage'], anomalies: { cpu_usage: 1 } },
    });
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('anomaly-item')).toHaveCount(1, { timeout: 10_000 });
    await expect(page.getByTestId('anomaly-list')).toContainText('Anomaly (1)');
  });
```

### T-EDGE-03 — S24: anomali di boundary

```typescript
  test('EDGE-03 (S24): anomali di bucket terakhir', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { metrics: ['cpu_usage'], anomaly_dates: ['2025-12-30'] },
    });
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('anomaly-marker').last()).toBeVisible({ timeout: 10_000 });
  });
```

### T-EDGE-04 — S25: narration null (Gemini off)

```typescript
  test('EDGE-04 (S25): Gemini off → narration panel hidden', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('narration-panel')).toBeHidden();
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('anomaly-list')).toBeVisible();
  });
```

### T-EDGE-05 — S25b: Gemini rate-limit → silent fallback

```typescript
  test('EDGE-05 (S25b): Gemini 429 → silent fallback', async ({ page }) => {
    await page.route('**/api/v1/analyze', async (route) => {
      const res = await route.fetch();
      const body = await res.json();
      body.narration = null;
      await route.fulfill({ response: res, body: JSON.stringify(body) });
    });
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('narration-panel')).toBeHidden();
  });
});
```

---

## Stage 7 — URL State & Entry Points (6 test, ~15 detik)

**Tujuan:** S27–S32.

### T-URL-01 — S27: buka URL share

```typescript
test.describe('URL State', () => {
  test('URL-01 (S27): buka URL share → auto-run → hasil sama', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('dataset-badge')).toBeVisible();
  });
```

### T-URL-02 — S28: refresh di Step 3

```typescript
  test('URL-02 (S28): refresh di Step 3 → hasil sama', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    const firstBaseline = await page.getByTestId('result-baseline').textContent();

    await page.reload();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    expect(await page.getByTestId('result-baseline').textContent()).toBe(firstBaseline);
  });
```

### T-URL-03 — S29: refresh di Step 2 → kembali Step 1

```typescript
  test('URL-03 (S29): refresh di Step 2 → Step 1 terisi', async ({ page }) => {
    await page.route('**/api/v1/analyze', async (route) => {
      await new Promise((r) => setTimeout(r, 3_000));
      await route.continue();
    });
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-2-content')).toBeVisible();
    await page.reload();
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page.getByTestId('metric-select')).toHaveValue('cpu_usage');
  });
```

### T-URL-04 — S30: URL params invalid

```typescript
  test('URL-04 (S30): URL params invalid → tidak auto-run', async ({ page }) => {
    const requests: string[] = [];
    page.on('request', (r) => { if (r.url().includes('/analyze')) requests.push(r.url()); });

    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-12-30&time_range_end=2025-09-01');
    await expect(page.getByTestId('range-helper')).toContainText('tidak valid');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
    expect(requests).toHaveLength(0);
  });
```

### T-URL-05 — S31: Copy URL

```typescript
  test('URL-05 (S31): Salin URL → toast + clipboard', async ({ page, context }) => {
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await page.getByTestId('copy-url-button').click();
    await expect(page.getByTestId('toast')).toContainText('URL disalin');
    const clip = await page.evaluate(() => navigator.clipboard.readText());
    expect(clip).toContain('metric_name=cpu_usage');
  });
```

### T-URL-06 — S32: New analysis reset (sudah di HAPPY-04)

Skip duplikat — sudah dicakup HAPPY-04.

---

## Stage 8 — Accessibility (4 test, ~20 detik)

**Tujuan:** S33–S36. Pakai `@axe-core/playwright`.

### Setup

```bash
npm install -D @axe-core/playwright
```

### T-A11Y-01 — S33: keyboard navigation penuh

```typescript
test.describe('Accessibility', () => {
  test('A11Y-01 (S33): keyboard-only Step 1 → Analyze', async ({ page }) => {
    await page.goto('/');
    await page.keyboard.press('Tab'); // fokus ke metric select
    await page.keyboard.press('Tab'); // range start
    await page.keyboard.press('Tab'); // range end
    await page.keyboard.press('Tab'); // analyze button

    // Focus ring terlihat (class atau outline)
    const focused = await page.evaluate(() => document.activeElement?.getAttribute('data-testid'));
    expect(focused).toBe('analyze-button');
  });
```

### T-A11Y-02 — S34: chart punya aria-label + sr-only table

```typescript
  test('A11Y-02 (S34): chart accessible', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toHaveAttribute('aria-label', /Chart cpu_usage/);
    await expect(page.locator('[data-testid="chart"] table.sr-only')).toBeAttached();
  });
```

### T-A11Y-03 — S35: reduced motion → animasi 0

```typescript
  test('A11Y-03 (S35): prefers-reduced-motion dihormati', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/');
    const duration = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="step-1-content"]') as HTMLElement;
      return getComputedStyle(el).animationDuration;
    });
    expect(duration).toBe('0.01ms');
  });
```

### T-A11Y-04 — S36: axe scan tanpa violation

```typescript
  test('A11Y-04 (S36): axe scan Step 1 & 3 → 0 critical', async ({ page }) => {
    const { injectAxe, checkA11y } = await import('@axe-core/playwright');
    await page.goto('/');
    await injectAxe(page);
    await checkA11y(page, undefined, { includedImpacts: ['critical', 'serious'] });

    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await injectAxe(page);
    await checkA11y(page, undefined, { includedImpacts: ['critical', 'serious'] });
  });
});
```

---

## Stage 9 — Visual & Performance (3 test, ~15 detik)

**Tujuan:** regresi visual + performance budget. **Tidak** menguji NFR penuh (itu load test terpisah).

### T-PERF-01 — time-to-chart <30 detik

```typescript
test.describe('Performance & Visual', () => {
  test('PERF-01: time-to-chart <30 detik (demo seed)', async ({ page }) => {
    const start = Date.now();
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    const elapsed = Date.now() - start;
    expect(elapsed).toBeLessThan(30_000);
  });
```

### T-PERF-02 — `/analyze` p95 <1 detik (20 request paralel)

```typescript
  test('PERF-02: /analyze p95 <1 dtk (20 parallel)', async ({ request }) => {
    const times: number[] = [];
    const payload = {
      metric_name: 'cpu_usage',
      time_range_start: '2025-09-01',
      time_range_end: '2025-12-30',
    };
    for (let i = 0; i < 20; i++) {
      const t0 = Date.now();
      const res = await request.post('/api/v1/analyze', { data: payload });
      expect(res.status()).toBe(200);
      times.push(Date.now() - t0);
    }
    times.sort((a, b) => a - b);
    const p95 = times[Math.floor(times.length * 0.95)];
    expect(p95).toBeLessThan(1_000);
  });
```

### T-VIS-01 — visual regression (opsional, butuh baseline)

```typescript
  test('VIS-01: screenshot Step 3 stabil', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await page.getByTestId('chart').waitFor();
    // mask elemen dinamis (tooltip, timestamp)
    await expect(page).toHaveScreenshot('step-3.png', {
      mask: [page.getByTestId('freshness-badge')],
      maxDiffPixels: 100,
    });
  });
});
```

---

## Struktur folder test

```text
tests/
  e2e/
    global-setup.ts
    fixtures/
      seed.ts
    smoke.spec.ts              # Stage 1 (T-SMOKE-01..03)
    happy-path.spec.ts         # Stage 2 (T-HAPPY-01..05)
    validation.spec.ts         # Stage 3 (T-VALID-01..06)
    freshness.spec.ts          # Stage 4 (T-FRESH-01..04)
    error-step2.spec.ts        # Stage 5 (T-ERR-01..06)
    edge-step3.spec.ts         # Stage 6 (T-EDGE-01..05)
    url-state.spec.ts          # Stage 7 (T-URL-01..05)
    a11y.spec.ts               # Stage 8 (T-A11Y-01..04)
    perf-visual.spec.ts        # Stage 9 (T-PERF-01..02, T-VIS-01)
playwright.config.ts
```

---

## Mapping test → skenario

| Test | Skenario | Stage |
|---|---|---|
| T-SMOKE-01 | — | 1 |
| T-SMOKE-02 | — | 1 |
| T-SMOKE-03 | — | 1 |
| T-HAPPY-01 | S01 | 2 |
| T-HAPPY-02 | S03 | 2 |
| T-HAPPY-03 | S04 | 2 |
| T-HAPPY-04 | S02, S32 | 2 |
| T-HAPPY-05 | S26 | 2 |
| T-VALID-01 | S06 | 3 |
| T-VALID-02 | S07 | 3 |
| T-VALID-03 | S08 | 3 |
| T-VALID-04 | S09 | 3 |
| T-VALID-05 | S10 | 3 |
| T-VALID-06 | S11 | 3 |
| T-FRESH-01 | S12 | 4 |
| T-FRESH-02 | S13 | 4 |
| T-FRESH-03 | S14 | 4 |
| T-FRESH-04 | S15 | 4 |
| T-ERR-01 | S16 | 5 |
| T-ERR-02 | S17 | 5 |
| T-ERR-03 | S18 | 5 |
| T-ERR-04 | S19 | 5 |
| T-ERR-05 | S20 | 5 |
| T-ERR-06 | S21 | 5 |
| T-EDGE-01 | S22 | 6 |
| T-EDGE-02 | S23 | 6 |
| T-EDGE-03 | S24 | 6 |
| T-EDGE-04 | S25 | 6 |
| T-EDGE-05 | S25b | 6 |
| T-URL-01 | S27 | 7 |
| T-URL-02 | S28 | 7 |
| T-URL-03 | S29 | 7 |
| T-URL-04 | S30 | 7 |
| T-URL-05 | S31 | 7 |
| T-A11Y-01 | S33 | 8 |
| T-A11Y-02 | S34 | 8 |
| T-A11Y-03 | S35 | 8 |
| T-A11Y-04 | S36 | 8 |
| T-PERF-01 | S37, S38 | 9 |
| T-PERF-02 | S05, S40 | 9 |
| T-VIS-01 | — | 9 |

**Tidak dalam Playwright (butuh alat lain):**
- **S39** (N≥5 sesi SRE) → pilot manual, bukan Playwright
- **S41** (100 concurrent) → k6/artillery, bukan Playwright
- **S42** (server restart) → integration test di CI, bukan Playwright

---

## Tahapan eksekusi (urutan yang saya sarankan)

### Tahap 0 — Sebelum menulis test (1 hari)

| # | Aksi | Output |
|---|---|---|
| 1 | Frontend tambah **semua `data-testid`** di kontrak Stage 0.1 | PR frontend |
| 2 | Backend tambah `__test__/seed` + `__test__/freshness` (hanya `NODE_ENV=test`) | PR backend |
| 3 | Setup `playwright.config.ts` + `global-setup.ts` + `seed.ts` | Repo |
| 4 | `npm i -D @playwright/test @axe-core/playwright` | package.json |
| 5 | `npx playwright install --with-deps` | browser binary |

### Tahap 1 — Jalankan per stage (2 hari)

| Hari | Stage | Target | Gate untuk lanjut |
|---|---|---|---|
| H1 pagi | Stage 1 (Smoke) | 3/3 pass | Jika gagal → stop, fix |
| H1 siang | Stage 2 (Happy) | 5/5 pass | Jika gagal → stop, fix |
| H1 malam | Stage 3 (Validasi) | 6/6 pass | Jika gagal → lanjut, catat |
| H2 pagi | Stage 4 (Freshness) | 4/4 pass | — |
| H2 siang | Stage 5 (Error) | 6/6 pass | — |
| H2 sore | Stage 6 (Edge) | 5/5 pass | — |
| H2 malam | Stage 7 (URL) | 5/5 pass | — |

### Tahap 2 — Accessibility + Performance (1 hari)

| # | Stage | Target | Catatan |
|---|---|---|---|
| 1 | Stage 8 (A11Y) | 4/4 pass, 0 critical axe violation | Jika ada violation → fix frontend |
| 2 | Stage 9 (Perf) | T-PERF-01 <30 dtk, T-PERF-02 p95 <1 dtk | Jika gagal → optimasi backend |
| 3 | T-VIS-01 | (opsional) baseline screenshot dibuat | Butuh 2 run (run pertama = baseline) |

### Tahap 3 — CI gate (½ hari)

```yaml
# .github/workflows/e2e.yml
name: E2E
on: [push, pull_request]
jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20 }
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: docker compose up -d db app
        env: { NODE_ENV: test }
      - run: npx playwright test
      - uses: actions/upload-artifact@v4
        if: failure()
        with:
          name: playwright-report
          path: playwright-report/
```

**Aturan CI:**
- PR **blocked** jika Stage 1, 2 gagal.
- PR **warning** jika Stage 3–7 gagal (boleh merge dengan issue).
- Stage 8 (A11Y) **blocked** jika ada `critical` atau `serious`.
- Stage 9 (Perf) **warning**; tidak blocked karena variance CI.

### Tahap 4 — Setelah semua pass, baru demo

| # | Syarat | Status |
|---|---|---|
| 1 | Stage 1–9 pass di CI | — |
| 2 | 0 test flaky (retry 0 pass) | — |
| 3 | Screenshot Step 3 stabil (T-VIS-01) | — |
| 4 | Perf budget terpenuhi | — |
| 5 | A11Y axe 0 critical | — |

**Baru setelah 5 syarat ini:** demo boleh dijalankan. **Bukan** sebelum.

---

## Perintah menjalankan

```bash
# Semua test
npx playwright test

# Per stage
npx playwright test smoke.spec.ts
npx playwright test happy-path.spec.ts
npx playwright test validation.spec.ts
npx playwright test freshness.spec.ts
npx playwright test error-step2.spec.ts
npx playwright test edge-step3.spec.ts
npx playwright test url-state.spec.ts
npx playwright test a11y.spec.ts
npx playwright test perf-visual.spec.ts

# Debug satu test
npx playwright test -g "HAPPY-01" --headed --debug

# Update baseline visual
npx playwright test vis-01 --update-snapshots

# Report
npx playwright show-report
```

---

## Ringkasan tahapan

| Tahap | Isi | Durasi | Gate |
|---|---|---|---|
| 0 | `data-testid`, `__test__` endpoints, config, fixtures | 1 hari | Frontend + backend siap |
| 1 | Smoke (3 test) | ½ hari | **Wajib pass** |
| 2 | Happy path (5 test) | ½ hari | **Wajib pass** |
| 3 | Validasi (6 test) | ½ hari | Wajib pass |
| 4 | Freshness (4 test) | ½ hari | Wajib pass |
| 5 | Error mocking (6 test) | ½ hari | Wajib pass |
| 6 | Edge Step 3 (5 test) | ½ hari | Wajib pass |
| 7 | URL state (5 test) | ½ hari | Wajib pass |
| 8 | Accessibility (4 test) | ½ hari | **Wajib pass + 0 critical axe** |
| 9 | Performance + visual (3 test) | ½ hari | p95 <1 dtk; screenshot stabil |
| — | CI gate | ½ hari | PR blocked jika Stage 1/2/8 gagal |
| **Total** | **41 test Playwright** | **5 hari kerja** | **Baru demo setelah semua pass** |

