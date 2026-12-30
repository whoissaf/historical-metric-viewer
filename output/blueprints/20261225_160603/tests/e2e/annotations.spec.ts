import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 14 — Annotations', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('ANNOT-01: add → marker + tooltip, refresh & share URL tetap ada', async ({ page }) => {
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await page.getByTestId('annotation-toggle').click();
    await page.getByTestId('annotation-date').fill('2025-11-15');
    await page.getByTestId('annotation-note').fill('deploy v1.2');
    await page.getByTestId('annotation-submit').click();

    await expect(page.getByTestId('annotation-item')).toHaveCount(1);
    await expect(page.getByTestId('annotation-item')).toContainText('deploy v1.2');
    await expect(page.getByTestId('annotation-item')).toHaveAttribute('title', '2025-11-15 — deploy v1.2');
    await expect(page.getByTestId('annotation-marker')).toHaveCount(1);

    const sharedUrl = page.url();
    await page.reload();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('annotation-item')).toHaveCount(1);
    await expect(page.getByTestId('annotation-marker')).toHaveCount(1);

    const other = await page.context().newPage();
    await other.goto(sharedUrl);
    await expect(other.getByTestId('annotation-item')).toContainText('deploy v1.2');
    await other.close();
  });

  test('ANNOT-02: delete annotation menghapus marker & baris', async ({ page }) => {
    const api = page.request;
    await api.post('/api/v1/annotations', {
      data: { metric_name: 'cpu_usage', bucket_start: '2025-10-20', note: 'node restart' },
    });
    await page.goto(SHARE_URL);
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('annotation-item')).toHaveCount(1);
    await expect(page.getByTestId('annotation-marker')).toHaveCount(1);

    await page.getByTestId('annotation-delete').click();
    await expect(page.getByTestId('annotation-item')).toHaveCount(0);
    await expect(page.getByTestId('annotation-marker')).toHaveCount(0);
  });
});
