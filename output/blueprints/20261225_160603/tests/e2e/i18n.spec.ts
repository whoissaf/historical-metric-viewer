import { test, expect } from '@playwright/test';
import { resetSeed } from './fixtures/seed';

const SHARE_URL = '/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30';

test.describe('Stage 10 — i18n English', () => {
  test.beforeEach(async ({ request }) => {
    await resetSeed(request.baseURL ?? 'http://localhost:3000');
  });

  test('I18N-01: toggle ID → EN mengubah semua string & data-testid tetap sama', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('dataset-badge')).toHaveText('Dataset Sampel');
    await page.getByTestId('language-en').click();
    await expect(page.getByTestId('dataset-badge')).toHaveText('Sample Dataset');
    await expect(page.getByTestId('app-header')).toContainText('Sample Dataset');
    await expect(page.getByTestId('metric-select')).toBeVisible();
    await expect(page.getByTestId('analyze-button')).toBeVisible();
    await expect(page.getByTestId('language-toggle')).toBeVisible();

    await page.reload();
    await expect(page.getByTestId('dataset-badge')).toHaveText('Sample Dataset');
    await expect(page.getByTestId('language-en')).toHaveAttribute('aria-pressed', 'true');
  });

  test('I18N-02: E2E flow penuh dengan locale EN', async ({ page }) => {
    await page.goto('/');
    await page.getByTestId('language-en').click();
    await page.getByTestId('metric-select').selectOption('cpu_usage');
    await expect(page.getByTestId('metric-description')).toContainText('CPU usage average');
    await page.getByTestId('range-start').fill('2025-09-01');
    await page.getByTestId('range-end').fill('2025-12-30');
    await page.getByTestId('analyze-button').click();
    await expect(page.getByTestId('step-3-content')).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId('result-baseline')).toContainText('Baseline median');
    await expect(page.getByTestId('anomaly-empty')).toHaveCount(0);
    await expect(page.getByTestId('anomaly-list')).toContainText('Anomaly (3)');
    await expect(page.getByTestId('export-csv-button')).toContainText('Export CSV');
  });
});
