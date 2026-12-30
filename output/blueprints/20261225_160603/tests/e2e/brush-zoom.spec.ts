import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 17 — Chart Brush / Zoom', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('BRUSH-01: drag brush → chart zoom, baseline tidak berubah; reset → full range', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });

    const baselineBefore = await page.getByTestId('result-baseline').textContent();
    const bucketCountBefore = await page.locator('table.sr-only tbody tr').count();

    // Drag brush traveller ke kanan untuk mempersiapkan sub-range (zoom).
    // Recharts Brush (v2.15) melampirkan pointer event listener pada elemen SVG.
    // Gunakan page.mouse dengan koordinat dari boundingBox traveller dan delay antar tahap
    // agar React synthetic onMouseDown/onMouseMove/onMouseUp terpicu dan onChange
    // brush berjalan (startIndex berubah → isZoomed = true → reset-zoom-button muncul).
    const chart = page.getByTestId('chart');
    const brush = chart.locator('.recharts-brush-traveller').first();
    await brush.waitFor({ state: 'visible', timeout: 10_000 });
    // Pastikan traveller berada di dalam viewport sebelum page.mouse (tidak auto-scroll)
    await brush.scrollIntoViewIfNeeded();

    const brushBox = await brush.boundingBox();
    if (!brushBox) throw new Error('brush traveller tidak ditemukan');
    const centerX = brushBox.x + brushBox.width / 2;
    const centerY = brushBox.y + brushBox.height / 2;
    await page.mouse.move(centerX, centerY);
    await page.mouse.down();
    await page.waitForTimeout(100);
    await page.mouse.move(centerX + 300, centerY, { steps: 5 });
    await page.waitForTimeout(100);
    await page.mouse.up();
    await page.waitForTimeout(500);

    await expect(page.getByTestId('reset-zoom-button')).toBeVisible();
    const bucketCountZoomed = await page.locator('table.sr-only tbody tr').count();
    expect(bucketCountZoomed).toBeLessThan(bucketCountBefore);
    await expect(page.getByTestId('result-baseline')).toHaveText(baselineBefore);

    await page.getByTestId('reset-zoom-button').click();
    await expect(page.getByTestId('reset-zoom-button')).toHaveCount(0);
    const bucketCountReset = await page.locator('table.sr-only tbody tr').count();
    expect(bucketCountReset).toBe(bucketCountBefore);
  });
});
