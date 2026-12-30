import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 12 — Presets', () => {
  test.beforeEach(async ({ page, request }) => {
    const today = await page.evaluate(() => new Date().toISOString().slice(0, 10));
    const start = new Date(`${today}T00:00:00Z`);
    start.setUTCDate(start.getUTCDate() - 364);
    await resetSeed(request.baseURL ?? 'http://localhost:3000', {
      range: { start: start.toISOString().slice(0, 10), end: today },
    });
  });

  test('PRESET-01: klik [90d] → start = today - 89, end = today, analyze render', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('preset-90').click();

    const today = await page.evaluate(() => new Date().toISOString().slice(0, 10));
    const expectedStart = await page.evaluate(() => {
      const d = new Date();
      d.setUTCDate(d.getUTCDate() - 89);
      return d.toISOString().slice(0, 10);
    });
    await expect(page.getByTestId('range-start')).toHaveValue(expectedStart);
    await expect(page.getByTestId('range-end')).toHaveValue(today);
    await expect(page.getByTestId('analyze-button')).toBeEnabled();

    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
  });

  test('PRESET-02: [180d] & [365d] menghasilkan panjang hari inklusif tepat', async ({ page }) => {
    await page.goto('/');
    for (const [preset, days] of [['180', 180], ['365', 365]] as const) {
      await page.getByTestId(`preset-${preset}`).click();
      const start = await page.getByTestId('range-start').inputValue();
      const end = await page.getByTestId('range-end').inputValue();
      const actual = Math.round(
        (new Date(`${end}T00:00:00Z`).getTime() - new Date(`${start}T00:00:00Z`).getTime()) / 86_400_000
      ) + 1;
      expect(actual).toBe(days);
    }
  });
});
