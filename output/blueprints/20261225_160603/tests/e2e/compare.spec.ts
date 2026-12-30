import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 13 — Compare Period', () => {
  test.beforeEach(async ({ request }) => {
    // Previous period untuk SHARE_URL (2025-09-01 → 2025-12-30, 121 hari)
    // adalah 2025-05-03 → 2025-08-31 (120 hari). Seed rentang lebih lebar
    // agar periode sebelumnya juga punya data rollup.
    await resetSeed(request.baseURL ?? 'http://localhost:3000', {
      range: { start: '2025-05-01', end: '2025-12-30' },
      freshnessDays: 2,
    });
  });

  test('COMPARE-01: klik Compare → 2 line, delta panel, URL compare=1, refresh', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    const baselineBefore = await page.getByTestId('result-baseline').textContent();

    await page.getByTestId('compare-button').click();
    await expect(page.getByTestId('compare-delta')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('delta-median')).not.toHaveText('');
    await expect(page.getByTestId('delta-p95')).not.toHaveText('');
    await expect(page.getByTestId('delta-anomalies')).not.toHaveText('');
    await expect(page.locator('.recharts-line')).toHaveCount(2);
    expect(page.url()).toContain('compare=1');
    await expect(page.getByTestId('result-baseline')).toHaveText(baselineBefore!);

    await page.reload();
    await expect(page.getByTestId('compare-delta')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.recharts-line')).toHaveCount(2);
  });

  test('COMPARE-02: toggle Show previous period menyembunyikan line sebelumnya', async ({ page }) => {
    await page.goto(`${SHARE_URL}&compare=1`);
    await expect(page.getByTestId('compare-delta')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.recharts-line')).toHaveCount(2);
    await page.getByTestId('show-previous-toggle').uncheck();
    await expect(page.locator('.recharts-line')).toHaveCount(1);
    await page.getByTestId('show-previous-toggle').check();
    await expect(page.locator('.recharts-line')).toHaveCount(2);
  });
});
