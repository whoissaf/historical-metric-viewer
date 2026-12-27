import { useCallback, useEffect, useState } from 'react';
import { fetchMetrics } from '../lib/api';
import type { MetricOption } from '../lib/types';

type Status = 'loading' | 'ready' | 'empty' | 'error';

export function useMetrics() {
  const [metrics, setMetrics] = useState<MetricOption[]>([]);
  const [status, setStatus] = useState<Status>('loading');
  const [attempt, setAttempt] = useState(0);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let cancelled = false;
    setStatus('loading');
    fetchMetrics()
      .then((data) => {
        if (cancelled) return;
        setMetrics(data);
        setStatus(data.length === 0 ? 'empty' : 'ready');
      })
      .catch(() => {
        if (cancelled) return;
        setMetrics([]);
        setStatus('error');
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  return { metrics, status, retry };
}
