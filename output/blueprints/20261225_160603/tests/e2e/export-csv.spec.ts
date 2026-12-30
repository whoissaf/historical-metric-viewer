import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 16 — Export CSV', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('CSV-01: klik Export CSV → file hmv-cpu_usage-2025-09-01-2025-12-30.csv valid', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });

    const downloadPromise = page.waitForEvent('download');
    await page.getByTestId('export-csv-button').click();
    const download = await downloadPromise;

    expect(download.suggestedFilename()).toBe('hmv-cpu_usage-2025-09-01-2025-12-30.csv');
    const path = await download.path();
    expect(path).toBeTruthy();
  });
});
