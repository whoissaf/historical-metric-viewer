import { test, expect } from '@playwright/test';
import { AxeBuilder } from '@axe-core/playwright';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 11 — Dark Mode', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('DARK-01: toggle light → dark + persist localStorage & refresh', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('theme-toggle')).toHaveAttribute('data-theme', 'light');
    await page.getByTestId('theme-toggle').click();
    await expect(page.getByTestId('theme-toggle')).toHaveAttribute('data-theme', 'dark');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    const stored = await page.evaluate(() => window.localStorage.getItem('hmv:theme'));
    expect(stored).toBe('dark');

    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await expect(page.getByTestId('theme-toggle')).toHaveAttribute('data-theme', 'dark');
  });

  test('DARK-02: axe scan dark mode Step 1 & 3 → 0 critical/serious', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('theme-toggle').click();
    const step1 = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(step1.violations.filter((v) => ['critical', 'serious'].includes(v.impact))).toEqual([]);

    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    const step3 = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(step3.violations.filter((v) => ['critical', 'serious'].includes(v.impact))).toEqual([]);
  });

  test('DARK-03: visual regression baseline dark mode Step 1', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('theme-toggle').click();
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page).toHaveScreenshot('dark-step-1.png', {
      mask: [page.getByTestId('freshness-badge')],
      maxDiffPixels: 100,
      timeout: 15_000,
    });
  });
});
