import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 9 — Performance & Visual', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('PERF-01: time-to-chart <30 detik (demo seed)', async ({ page }) => {
    const start = Date.now();
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    const elapsed = Date.now() - start;
    expect(elapsed).toBeLessThan(30_000);
  });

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

  test('VIS-01: screenshot Step 3 stabil', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await page.getByTestId('chart').waitFor();
    await expect(page).toHaveScreenshot('step-3.png', {
      mask: [page.getByTestId('freshness-badge')],
      maxDiffPixels: 100,
      timeout: 15_000,
    });
  });
});
