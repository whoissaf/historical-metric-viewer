import { test, expect } from '@playwright/test';
import { AxeBuilder } from '@axe-core/playwright';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

async function assertNoCriticalSerious(page: import('@playwright/test').Page) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  const filtered = results.violations.filter((v) =>
    ['critical', 'serious'].includes(v.impact)
  );
  expect(filtered).toEqual([]);
}

test.describe('Stage 8 — Accessibility', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('A11Y-01 (S33): keyboard-only Step 1 → Analyze', async ({ page }) => {
    await page.goto('/');
    // Tunggu metrics siap agar metric-select termasuk dalam urutan tab.
    await expect(page.getByTestId('metric-select')).not.toBeDisabled();
    await page.keyboard.press('Tab');
    // Tab sampai tombol Analyze terfokus; header toggle (ID/EN, tema) + form
    // membutuhkan lebih banyak Tab dibanding v1.0 MVP.
    for (let i = 0; i < 24; i++) {
      const focused = await page.evaluate(() => document.activeElement?.getAttribute('data-testid'));
      if (focused === 'analyze-button') break;
      await page.keyboard.press('Tab');
    }
    const focused = await page.evaluate(() => document.activeElement?.getAttribute('data-testid'));
    expect(focused).toBe('analyze-button');
  });

  test('A11Y-02 (S34): chart accessible', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toHaveAttribute('aria-label', /Chart cpu_usage/);
    await expect(page.locator('[data-testid="chart"] table.sr-only')).toBeAttached();
  });

  test('A11Y-03 (S35): prefers-reduced-motion dihormati', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/');
    const duration = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="step-1-content"]') as HTMLElement;
      return getComputedStyle(el).animationDuration;
    });
    // Browsers serialize 0.01ms differently ('0.01ms', '0.00001s', '1e-05s').
    const ms = duration.endsWith('ms')
      ? parseFloat(duration)
      : duration.endsWith('s')
        ? parseFloat(duration) * 1000
        : parseFloat(duration);
    expect(ms).toBeLessThan(1);
  });

  test('A11Y-04 (S36): axe scan Step 1 & 3 → 0 critical', async ({ page }) => {
    await page.goto('/');
    await assertNoCriticalSerious(page);

    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await assertNoCriticalSerious(page);
  });
});
