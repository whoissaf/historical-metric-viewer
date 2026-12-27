import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

test.describe('Stage 4 — Freshness', () => {
  test.describe.configure({ mode: 'serial' });
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('FRESH-01 (S12): freshness 2 hari → hijau', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 2 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'ok');
    await expect(page.getByTestId('freshness-badge')).toContainText('Fresh');
    await expect(page.getByTestId('freshness-block-banner')).toBeHidden();
  });

  test('FRESH-02 (S13): freshness 12 hari → kuning, alur jalan', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 12 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'warn');
    await expect(page.getByTestId('freshness-badge')).toContainText('Stale');
    await expect(page.getByTestId('freshness-block-banner')).toBeHidden();

    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
  });

  test('FRESH-03 (S14): freshness 45 hari → merah + block', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 45 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'block');
    await expect(page.getByTestId('freshness-block-banner')).toContainText('Data terakhir >30 hari lalu');
    await expect(page.getByTestId('analyze-button')).toBeDisabled();
  });

  test('FRESH-04 (S15): freshness berubah setelah refresh', async ({ page, request }) => {
    await request.post('/api/v1/__test__/freshness', { data: { days: 12 } });
    await page.goto('/');
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'warn');

    await request.post('/api/v1/__test__/freshness', { data: { days: 1 } });
    await page.reload();
    await expect(page.getByTestId('freshness-badge')).toHaveAttribute('data-state', 'ok');
  });
});
