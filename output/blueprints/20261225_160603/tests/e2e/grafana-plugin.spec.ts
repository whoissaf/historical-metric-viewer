import { test, expect, APIRequestContext } from '@playwright/test';
import { spawn, ChildProcess } from 'child_process';
import path from 'path';

/**
 * E2E Playwright untuk Grafana Integration v1.1 (Opsi B).
 * Menutupi 5 skenario yang sama dengan grafana-plugin/tests/integration/plugin_test.go:
 *   GP-01 ↔ TestCheckHealthIntegration
 *   GP-02 ↔ TestMetricsEndpointIntegration
 *   GP-03 ↔ TestAnalyzeEndpointIntegration
 *   GP-04 ↔ TestVersionFieldIntegration
 *   GP-05 ↔ TestAPIKeyAuthIntegration
 *
 * Dijalankan terhadap Grafana 10.4.19 + HM Viewer backend + PostgreSQL yang aktif.
 */
const GRAFANA_URL = process.env.GRAFANA_URL ?? 'http://127.0.0.1:3011';
const BACKEND_URL = process.env.BACKEND_URL ?? 'http://host.docker.internal:8000';
const BLUEPRINT_DIR = path.resolve(__dirname, '../..');
let datasourceUid = '';

function proxy(): string {
  return `${GRAFANA_URL}/api/datasources/proxy/uid/${datasourceUid}`;
}

async function ensureDatasource(request: APIRequestContext) {
  const listRes = await request.get(`${GRAFANA_URL}/api/datasources`);
  expect(listRes.status()).toBe(200);
  const list = await listRes.json();
  const existing = list.find((d: any) => d.type === 'hmviewer-datasource');
  if (existing) {
    datasourceUid = existing.uid;
    // Pastikan url proxy mengarah ke backend host yang aktif
    if (existing.url !== BACKEND_URL) {
      await request.put(`${GRAFANA_URL}/api/datasources/uid/${datasourceUid}`, {
        data: { ...existing, url: BACKEND_URL, jsonData: { url: BACKEND_URL, timeout: 30 } },
      });
    }
  } else {
    const created = await request.post(`${GRAFANA_URL}/api/datasources`, {
      data: {
        name: 'HM Viewer',
        type: 'hmviewer-datasource',
        access: 'proxy',
        url: BACKEND_URL,
        jsonData: { url: BACKEND_URL, timeout: 30 },
      },
    });
    expect(created.status(), await created.text()).toBe(200);
    datasourceUid = (await created.json()).datasource.uid;
  }

  // Dataset seed v1.0 berhenti 2025-12-30; set freshness override 0 agar /analyze tidak 423
  await request.post('http://127.0.0.1:8000/api/v1/__test__/freshness', {
    data: { days: 0 },
  });
}

test.describe('Stage 18 — Grafana Integration v1.1 (5 skenario integration Go)', () => {
  test.beforeAll(async ({ request }) => {
    await ensureDatasource(request);
  });

  test('GP-01 (↔ TestCheckHealthIntegration): plugin ter-load & Save & Test /health OK', async ({ page, request }) => {
    const plugins = await (await request.get(`${GRAFANA_URL}/api/plugins`)).json();
    const hmv = plugins.find((p: any) => p.id === 'hmviewer-datasource');
    expect(hmv, 'plugin hmviewer-datasource harus terdaftar').toBeTruthy();
    expect(hmv.enabled).toBe(true);
    expect(hmv.type).toBe('datasource');

    const healthRes = await request.get(`${proxy()}/api/v1/health`);
    expect(healthRes.status()).toBe(200);
    const health = await healthRes.json();
    expect(health.rollup_ok).toBe(true);
    expect(health.freshness_days).toBeGreaterThanOrEqual(0);

    // Buka UI konfigurasi datasource di Grafana — memuat dist/module.js plugin di browser
    await page.goto(`${GRAFANA_URL}/datasources/edit/${datasourceUid}`);
    const urlInput = page.getByPlaceholder('http://localhost:8000');
    await expect(urlInput).toBeVisible({ timeout: 20_000 });
    await expect(urlInput).toHaveValue(BACKEND_URL);
    await expect(page.getByText('API Key')).toBeVisible();

    // Sinkronkan opsi plugin lalu jalankan CheckHealth via tombol Save and Test Grafana
    await urlInput.fill(BACKEND_URL);
    const failedRequests: string[] = [];
    page.on('requestfailed', (r) => failedRequests.push(r.url()));
    await page.getByTestId('data-testid Data source settings page Save and Test button').click();
    await expect(page.getByText(/Data source is working/i)).toBeVisible({ timeout: 20_000 });
    expect(failedRequests.filter((u) => u.includes('hmviewer'))).toEqual([]);
  });

  test('GP-02 (↔ TestMetricsEndpointIntegration): /api/v1/metrics → 3 metrik', async ({ request }) => {
    const res = await request.get(`${proxy()}/api/v1/metrics`);
    expect(res.status()).toBe(200);
    const metrics = await res.json();
    expect(metrics).toHaveLength(3);
    expect(metrics.map((m: any) => m.metric_name)).toEqual(
      expect.arrayContaining(['cpu_usage', 'mem_usage', 'disk_io'])
    );
  });

  test('GP-03 (↔ TestAnalyzeEndpointIntegration): /api/v1/analyze → buckets + anomalies + baseline', async ({ request }) => {
    const res = await request.post(`${proxy()}/api/v1/analyze`, {
      data: {
        metric_name: 'cpu_usage',
        time_range_start: '2025-09-01',
        time_range_end: '2025-12-30',
      },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.metric_name).toBe('cpu_usage');
    expect(body.buckets.length).toBeGreaterThan(90);
    expect(body.anomalies.length).toBeGreaterThan(0);
    expect(body.baseline.p95).toBeGreaterThan(0);
    expect(body.baseline.median).toBeGreaterThan(0);
  });

  test('GP-04 (↔ TestVersionFieldIntegration): /api/v1/health mengandung version', async ({ request }) => {
    const res = await request.get(`${proxy()}/api/v1/health`);
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty('version', '1.0.0');
  });

  test('GP-05 (↔ TestAPIKeyAuthIntegration): HMVIEWER_API_KEY → 401 tanpa Bearer, 200 dengan Bearer', async ({ request }) => {
    const authPort = 8002;
    const python = path.join(BLUEPRINT_DIR, '.venv/bin/python3');
    const proc: ChildProcess = spawn(
      python,
      ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', String(authPort)],
      {
        cwd: BLUEPRINT_DIR,
        env: {
          ...process.env,
          DATABASE_URL: 'postgresql://metricview_app:metricview_app_secret@127.0.0.1:5432/metricview',
          NODE_ENV: 'test',
          HMVIEWER_API_KEY: 'test-key-123',
        },
        stdio: 'ignore',
      }
    );

    try {
      let ready = false;
      for (let i = 0; i < 30; i++) {
        try {
          const probe = await request.get(`http://127.0.0.1:${authPort}/api/v1/health`, {
            headers: { Authorization: 'Bearer test-key-123' },
          });
          if (probe.status() === 200) {
            ready = true;
            break;
          }
        } catch {
          // belum listen
        }
        await new Promise((r) => setTimeout(r, 500));
      }
      expect(ready, 'backend auth port 8002 harus siap').toBe(true);

      const noAuth = await request.get(`http://127.0.0.1:${authPort}/api/v1/health`);
      expect(noAuth.status()).toBe(401);
      expect((await noAuth.json()).code).toBe('UNAUTHORIZED');

      const wrong = await request.get(`http://127.0.0.1:${authPort}/api/v1/health`, {
        headers: { Authorization: 'Bearer wrong-key' },
      });
      expect(wrong.status()).toBe(401);

      const ok = await request.get(`http://127.0.0.1:${authPort}/api/v1/health`, {
        headers: { Authorization: 'Bearer test-key-123' },
      });
      expect(ok.status()).toBe(200);
      expect((await ok.json()).rollup_ok).toBe(true);
    } finally {
      proc.kill('SIGTERM');
    }
  });
});
