import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 6 — Edge Step 3', () => {
  test.describe.configure({ mode: 'serial' });
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('EDGE-01 (S22): bucket gap → line putus', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { gap_days: ['2025-10-12', '2025-10-13', '2025-10-14'], freshness_days: 2 },
    });
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toHaveAttribute('data-gap-count', '3');
    const baselineText = await page.getByTestId('result-baseline').textContent();
    expect(baselineText).not.toContain('median 0');
  });

  test('EDGE-02 (S23): 1 anomali → judul "Anomaly (1)"', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { metrics: ['cpu_usage'], anomalies: { cpu_usage: 1 }, freshness_days: 2 },
    });
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('anomaly-item')).toHaveCount(1, { timeout: 10_000 });
    await expect(page.getByTestId('anomaly-list')).toContainText('Anomaly (1)');
  });

  test('EDGE-03 (S24): anomali di bucket terakhir', async ({ page, request }) => {
    await request.post('/api/v1/__test__/seed', {
      data: { metrics: ['cpu_usage'], anomaly_dates: ['2025-12-30'], freshness_days: 2 },
    });
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('anomaly-marker').last()).toBeVisible({ timeout: 10_000 });
  });

  test('EDGE-04 (S25): Gemini off → narration panel hidden', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('narration-panel')).toBeHidden();
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('anomaly-list')).toBeVisible();
  });

  test('EDGE-05 (S25b): Gemini 429 → silent fallback', async ({ page }) => {
    await page.route('**/api/v1/analyze', async (route) => {
      const res = await route.fetch();
      const body = await res.json();
      body.narration = null;
      await route.fulfill({ response: res, body: JSON.stringify(body) });
    });
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('narration-panel')).toBeHidden();
  });
});
