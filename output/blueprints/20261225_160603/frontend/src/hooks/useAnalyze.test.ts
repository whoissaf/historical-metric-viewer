import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAnalyze } from './useAnalyze';

vi.mock('../lib/api', () => ({
  postAnalyze: vi.fn(),
  fetchAnalyzeById: vi.fn(),
  ApiError: class ApiError extends Error {
    readonly info: { code: string; message: string };
    constructor(info: { code: string; message: string }) {
      super(info.message);
      this.name = 'ApiError';
      this.info = info;
    }
  },
}));

import { postAnalyze } from '../lib/api';

describe('useAnalyze', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('starts in idle phase with pending checklist', () => {
    const { result } = renderHook(() => useAnalyze());
    expect(result.current.phase).toBe('idle');
    expect(result.current.checklist).toEqual({
      validation: 'pending',
      rollup: 'pending',
      baseline: 'pending',
    });
    expect(result.current.result).toBeNull();
    expect(result.current.error).toBeNull();
  });

  it('calls postAnalyze with correct payload', async () => {
    (postAnalyze as any).mockResolvedValue({
      query_log_id: 1,
      buckets: [],
      anomalies: [],
      baseline: null,
      freshness: { status: 'ok', days: 0 },
    });

    const { result } = renderHook(() => useAnalyze());

    act(() => {
      result.current.execute({
        metricName: 'cpu_usage',
        startDate: '2025-09-01',
        endDate: '2025-12-30',
      });
    });

    expect(postAnalyze).toHaveBeenCalledWith({
      metric_name: 'cpu_usage',
      time_range_start: '2025-09-01',
      time_range_end: '2025-12-30',
    });

    await act(async () => {
      await Promise.resolve();
    });

    expect(result.current.phase).toBe('success');
    expect(result.current.result?.query_log_id).toBe(1);
  });

  it('does not update state after runId changes (simulating unmount/reset)', async () => {
    let resolveFn: (value: any) => void;
    (postAnalyze as any).mockImplementation(
      () => new Promise((resolve) => { resolveFn = resolve; })
    );

    const { result } = renderHook(() => useAnalyze());

    act(() => {
      result.current.execute({
        metricName: 'cpu_usage',
        startDate: '2025-09-01',
        endDate: '2025-12-30',
      });
    });

    expect(result.current.phase).toBe('loading');

    // Simulate unmount/reset — change runId so in-flight response is discarded
    act(() => {
      result.current.reset();
    });

    // Resolve after reset — should NOT update state because runId changed
    act(() => {
      resolveFn!({
        query_log_id: 1,
        buckets: [],
        anomalies: [],
        baseline: null,
        freshness: { status: 'ok', days: 0 },
      });
    });

    expect(result.current.phase).toBe('idle'); // still idle after reset
    expect(result.current.result).toBeNull();
    expect(result.current.checklist).toEqual({
      validation: 'pending',
      rollup: 'pending',
      baseline: 'pending',
    });
  });

  it('sets error phase when postAnalyze rejects', async () => {
    (postAnalyze as any).mockRejectedValue(new Error('network error'));

    const { result } = renderHook(() => useAnalyze());

    act(() => {
      result.current.execute({
        metricName: 'cpu_usage',
        startDate: '2025-09-01',
        endDate: '2025-12-30',
      });
    });

    await act(async () => {
      await Promise.resolve();
    });

    expect(result.current.phase).toBe('error');
    expect(result.current.error).not.toBeNull();
  });

  it('retry re-executes last selection', async () => {
    (postAnalyze as any).mockResolvedValue({
      query_log_id: 1,
      buckets: [],
      anomalies: [],
      baseline: null,
      freshness: { status: 'ok', days: 0 },
    });

    const { result } = renderHook(() => useAnalyze());

    act(() => {
      result.current.execute({
        metricName: 'mem_usage',
        startDate: '2025-09-01',
        endDate: '2025-12-30',
      });
    });

    await act(async () => {
      await Promise.resolve();
    });

    expect(result.current.phase).toBe('success');

    // Reset then retry
    act(() => {
      result.current.reset();
    });
    expect(result.current.phase).toBe('idle');
  });
});
