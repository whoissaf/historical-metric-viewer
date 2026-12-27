import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 3 — Validasi Step 1', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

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

  test('VALID-02 (S07): range 400 hari → error Max 365', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2024-10-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await expect(page.getByTestId('range-helper')).toHaveText('Max 365 hari');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });

  test('VALID-03 (S08): end sebelum start → error', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-12-30');
    await page.getByTestId('range-end').fill('2025-09-01');
    await expect(page.getByTestId('range-helper')).toContainText('tidak valid');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });

  test('VALID-04 (S09): /metrics 500 → alert + Retry', async ({ page }) => {
    await page.route('**/api/v1/metrics', (route) =>
      route.fulfill({ status: 500, body: JSON.stringify({ code: 'INTERNAL', message: 'x', retryable: true }) })
    );
    await page.goto('/');
    await expect(page.getByTestId('step-1-error')).toContainText('Gagal memuat daftar metrik');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();

    await page.unroute('**/api/v1/metrics');
    await page.getByRole('button', { name: 'Coba lagi' }).click();
    await expect(page.getByTestId('metric-select').locator('option')).toHaveCount(3);
  });

  test('VALID-05 (S10): /metrics empty → alert info', async ({ page }) => {
    await page.route('**/api/v1/metrics', (route) =>
      route.fulfill({ status: 200, body: '[]' })
    );
    await page.goto('/');
    await expect(page.getByTestId('step-1-error')).toContainText('Belum ada metrik');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });

  test('VALID-06 (S11): tamper metric via URL → 400', async ({ page }) => {
    await page.goto('/?metric_name=invalid_metric&time_range_start=2025-09-01&time_range_end=2025-12-30');
    await expect(page.getByTestId('step-2-error')).toContainText('Metrik tidak dikenal', { timeout: 8_000 });
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });
});
