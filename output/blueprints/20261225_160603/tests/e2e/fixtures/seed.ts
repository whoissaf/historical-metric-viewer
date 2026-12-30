import { request, type APIRequestContext } from '@playwright/test';

export const SEED = {
  metrics: ['cpu_usage', 'mem_usage', 'disk_io'],
  range: { start: '2025-09-01', end: '2025-12-30' }, // 121 hari
  freshness: 2, // hari
  anomalies: { cpu_usage: 3, mem_usage: 2, disk_io: 0 },
} as const;

export interface SeedOptions {
  range?: { start: string; end: string };
  freshnessDays?: number;
}

export async function resetSeed(baseURL?: string, options?: SeedOptions): Promise<void> {
  // Endpoint __test__/seed hanya ada di backend (port 8000), bukan frontend (3000).
  // Gunakan SEED_BASE_URL (default 8000) agar seed selalu ke backend,
  // terlepas dari baseURL yang diteruskan caller.
  const seedBase = process.env.SEED_BASE_URL ?? 'http://127.0.0.1:8000';
  const api: APIRequestContext = await request.newContext({ baseURL: seedBase });
  await api.post('/api/v1/__test__/seed', {
    data: {
      metrics: SEED.metrics,
      range: options?.range ?? SEED.range,
      freshness_days: options?.freshnessDays ?? SEED.freshness,
      anomalies: SEED.anomalies,
    },
    timeout: 30_000,
  });
  await api.dispose();
}

export async function setFreshness(baseURL: string, days: number): Promise<void> {
  const seedBase = process.env.SEED_BASE_URL ?? 'http://127.0.0.1:8000';
  const api: APIRequestContext = await request.newContext({ baseURL: seedBase });
  await api.post('/api/v1/__test__/freshness', { data: { days } });
  await api.dispose();
}
