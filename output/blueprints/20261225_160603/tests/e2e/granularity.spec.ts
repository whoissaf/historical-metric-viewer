import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 15 — Granularity', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('GRAN-01: pilih week + range 180d → chart ~26 buckets, baseline terhitung', async ({ page }) => {
    const today = '2025-12-30';
    const start = '2025-07-01'; // 183 hari
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill(start);
    await page.getByTestId('range-end').fill(today);
    await page.getByTestId('granularity-week').click();
    await expect(page.getByTestId('granularity-week')).toHaveAttribute('aria-pressed', 'true');

    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('result-baseline')).toContainText('Baseline median');

    const bucketCount = await page.locator('table.sr-only tbody tr').count();
    expect(bucketCount).toBeGreaterThanOrEqual(25);
    expect(bucketCount).toBeLessThanOrEqual(27);
  });
});
