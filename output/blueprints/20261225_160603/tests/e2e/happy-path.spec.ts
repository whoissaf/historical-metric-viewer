import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 2 — Happy Path', () => {
  test.describe.configure({ mode: 'serial' });
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('HAPPY-01 (S01): analisis pertama kali cpu_usage 90+ hari', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await expect(page.getByTestId('metric-description')).toContainText('CPU');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await expect(page.getByTestId('analyze-button')).toBeEnabled();

    // Tahan respons agar checklist Step 2 dapat diobservasi di semua engine
    // (termasuk webkit yang transfer respons lebih cepat).
    await page.route('**/api/v1/analyze', async (route) => {
      await new Promise((r) => setTimeout(r, 700));
      await route.continue();
    });
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-2-content')).toBeVisible();
    await expect(page.getByTestId('progress-checklist')).toBeVisible();

    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('anomaly-list')).toBeVisible();
    await expect(page.getByTestId('anomaly-item')).toHaveCount(3);
    await expect(page.getByTestId('result-baseline')).toContainText('Baseline median');
    await expect(page.getByTestId('result-baseline')).toContainText('3 Anomaly');
    await expect(page.getByTestId('dataset-badge')).toBeVisible();
    expect(page.url()).toContain('metric_name=cpu_usage');
    expect(page.url()).toContain('time_range_start=2025-09-01');
  });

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

  test('HAPPY-03 (S04): range 90 hari tepat valid', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-10-01');
    await page.getByTestId('range-end').fill('2025-12-29');
    await expect(page.getByTestId('analyze-button')).toBeEnabled();
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });

  test('HAPPY-04 (S02): Analisis lain reset state & URL', async ({ page }) => {
    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });

    // Klik memicu navigasi balik ke Step 1 (tombol dilepas dari DOM).
    // { force: true } diperlukan karena tombol 'new-analysis-button' di-unmount segera
    // setelah klik (state reset memicu re-render yang menghapus elemen dari DOM).
    // Tanpa force, Playwright menunggu actionability/stability yang tak tercapai
    // karena elemen sudah tidak ada saat evaluasi, menyebabkan timeout.
    // Revisi: ini adalah workaround sengaja untuk timing race antara state reset
    // dan DOM unmount, bukan indikasi elemen tersembunyi atau disabled.
    await page.getByTestId('new-analysis-button').click({ force: true });
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page.getByTestId('toast')).toContainText('Analisis direset');
    expect(page.url()).not.toContain('metric_name=');
    await expect(page.getByTestId('metric-select')).toHaveValue('');
  });

  test('HAPPY-05 (S26): Narration tampil jika Gemini aktif', async ({ page }) => {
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
