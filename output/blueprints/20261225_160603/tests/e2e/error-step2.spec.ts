import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 5 — Error Step 2 (mock)', () => {
  test.describe.configure({ mode: 'serial' });
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  async function fillValid(page: import('@playwright/test').Page) {
    await page.goto('/');
    await expect(page.getByTestId('metric-select')).not.toBeDisabled();
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();
  }

  test('ERR-01 (S16): POST /analyze timeout', async ({ page }) => {
    // Tahan respons lebih dari 10 detik (lebih lama dari AbortSignal.timeout di frontend)
    // sehingga timeout klien yang memicu TIMEOUT terpicu.
    await page.route('**/api/v1/analyze', async (route) => {
      await new Promise((r) => setTimeout(r, 15_000));
      await route.continue();
    });
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('timeout', { timeout: 16_000 });
    await expect(page.getByTestId('step-2-retry')).toBeVisible();
  });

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
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('kesalahan server');
    await page.getByTestId('step-2-retry').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });

  test('ERR-03 (S18): 400 INVALID_RANGE', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 400, body: JSON.stringify({ code: 'INVALID_RANGE', message: 'x', retryable: false }) })
    );
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('Rentang tidak valid');
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });

  test('ERR-04 (S19): 400 NO_DATA', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 400, body: JSON.stringify({ code: 'NO_DATA', message: 'x', retryable: false }) })
    );
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('Tidak ada data di rentang ini.');
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });

  test('ERR-05 (S20): 423 FRESHNESS_BLOCK', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ status: 423, body: JSON.stringify({ code: 'FRESHNESS_BLOCK', message: 'x', retryable: false }) })
    );
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('Data terlalu lama (>30 hari)');
    await expect(page.getByTestId('step-2-back')).toBeVisible();
  });

  test('ERR-06 (S21): network error → Coba lagi', async ({ page }) => {
    await page.route('**/api/v1/analyze', (route) => route.abort('failed'));
    await fillValid(page);
    await expect(page.getByTestId('step-2-error')).toContainText('Tidak dapat terhubung ke server');
    await expect(page.getByTestId('step-2-retry')).toBeVisible();
  });
});
