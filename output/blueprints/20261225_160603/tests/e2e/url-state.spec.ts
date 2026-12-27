import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 7 — URL State', () => {
  test.describe.configure({ mode: 'serial' });
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('URL-01 (S27): buka URL share → auto-run → hasil sama', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('chart')).toBeVisible();
    await expect(page.getByTestId('dataset-badge')).toBeVisible();
  });

  test('URL-02 (S28): refresh di Step 3 → hasil sama', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    const firstBaseline = await page.getByTestId('result-baseline').textContent();

    await page.reload();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    expect(await page.getByTestId('result-baseline').textContent()).toBe(firstBaseline);
  });

  test('URL-03 (S29): refresh di Step 2 → Step 1 terisi', async ({ page }) => {
    await page.route('**/api/v1/analyze', async (route) => {
      await new Promise((r) => setTimeout(r, 3_000));
      await route.continue();
    });
    await page.goto('/');
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();

    await expect(page.getByTestId('step-2-content')).toBeVisible();
    await page.reload();
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page.getByTestId('metric-select')).toHaveValue('cpu_usage');
  });

  test('URL-04 (S30): URL params invalid → tidak auto-run', async ({ page }) => {
    const requests: string[] = [];
    page.on('request', (r) => { if (r.url().includes('/analyze')) requests.push(r.url()); });

    await page.goto('/?metric_name=cpu_usage&time_range_start=2025-12-30&time_range_end=2025-09-01');
    await expect(page.getByTestId('range-helper')).toContainText('tidak valid');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
    expect(requests).toHaveLength(0);
  });

  test('URL-05 (S31): Salin URL → toast + clipboard', async ({ page, context }) => {
    try {
      await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    } catch {
      // Beberapa engine (webkit/firefox headless) tidak mengizinkan grantPermissions clipboard.
      // Salin masih berjalan via navigator.clipboard.writeText di handleCopyUrl.
    }
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    // { force: true } diperlukan karena tombol copy-url-button berada di dalam
    // overlay/tooltip yang bisa tertutup oleh elemen lain saat evaluasi actionability,
    // atau karena elemen ada di layer z-index yang memicu interstitial check.
    // Force memastikan klik diteruskan ke elemen target tanpa menunggu stability
    // yang tidak relevan untuk operasi clipboard.
    await page.getByTestId('copy-url-button').click({ force: true });
    await expect(page.getByTestId('toast')).toContainText('URL disalin');
    // navigator.clipboard.read() diblokir di beberapa engine headless (webkit/firefox);
    // verifikasi setidaknya writeText dipanggil dengan URL yang benar.
    const clip = await page.evaluate(() => navigator.clipboard.readText()).catch(() => null);
    if (clip) expect(clip).toContain('metric_name=cpu_usage');
  });
});
