import { test, expect } from '@playwright/test';

test.describe('Stage 1 — Smoke', () => {
  test('SMOKE-01: app terbuka, badge Dataset Sampel tampil', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('app-header')).toBeVisible();
    await expect(page.getByTestId('dataset-badge')).toHaveText('Dataset Sampel');
    await expect(page.getByTestId('step-1-content')).toBeVisible();
    await expect(page.getByTestId('step-2-content')).toBeHidden();
    await expect(page.getByTestId('step-3-content')).toBeHidden();
  });

  test('SMOKE-02: /metrics mengembalikan 3 metrik', async ({ page, request }) => {
    const res = await request.get('/api/v1/metrics');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveLength(3);
    expect(body.map((m: { metric_name: string }) => m.metric_name).sort()).toEqual(
      ['cpu_usage', 'disk_io', 'mem_usage']
    );

    await page.goto('/');
    await expect(page.getByTestId('metric-select')).toBeVisible();
    await expect(page.getByTestId('metric-select').locator('option')).toHaveCount(3);
  });

  test('SMOKE-03: /health melaporkan rollup_ok & freshness', async ({ request }) => {
    const res = await request.get('/api/v1/health');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.rollup_ok).toBe(true);
    expect(body.demo_schema_ok).toBe(true);
    expect(body.freshness_days).toBe(2);
  });
});
