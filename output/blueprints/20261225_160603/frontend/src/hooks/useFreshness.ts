import { useCallback, useEffect, useState } from 'react';
import { fetchHealth } from '../lib/api';
import { addDays, toIsoDate } from '../lib/date';
import { GLOSSARY } from '../lib/glossary';
import type { FreshnessLevel } from '../lib/types';

export function getFreshnessLevel(days: number | null): FreshnessLevel {
  if (days === null || !Number.isFinite(days) || days < 0) return 'unavailable';
  if (days > GLOSSARY.freshness.blockDays) return 'block';
  if (days > GLOSSARY.freshness.warningDays) return 'warn';
  return 'ok';
}

export function useFreshness() {
  const [freshnessDays, setFreshnessDays] = useState<number | null>(null);
  const [lastBucket, setLastBucket] = useState<string | null>(null);
  const [rollupOk, setRollupOk] = useState(true);
  const [attempt, setAttempt] = useState(0);

  const refresh = useCallback(() => setAttempt((n) => n + 1), []);

  const applyResultFreshness = useCallback((days: number, maxBucket: string) => {
    setFreshnessDays(days);
    setLastBucket(maxBucket);
    setRollupOk(true);
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((health) => {
        if (cancelled) return;
        setRollupOk(health.rollup_ok);
        const days = health.rollup_ok ? health.freshness_days : null;
        setFreshnessDays(days);
        setLastBucket(days === null ? null : addDays(toIsoDate(new Date()), -days));
      })
      .catch(() => {
        if (cancelled) return;
        setRollupOk(false);
        setFreshnessDays(null);
        setLastBucket(null);
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  return {
    freshnessDays,
    lastBucket,
    rollupOk,
    level: getFreshnessLevel(freshnessDays),
    refresh,
    applyResultFreshness,
  };
}
