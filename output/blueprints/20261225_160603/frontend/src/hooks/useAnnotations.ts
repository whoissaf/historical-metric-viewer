import { useCallback, useEffect, useState } from 'react';
import { deleteAnnotation, fetchAnnotations, postAnnotation } from '../lib/api';
import { getActiveStrings } from '../lib/locale';
import type { Annotation } from '../lib/types';

export function useAnnotations(metricName: string, start: string, end: string) {
  const [items, setItems] = useState<Annotation[]>([]);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    if (!metricName || !start || !end) return;
    try {
      setItems(await fetchAnnotations(metricName, start, end));
      setError(null);
    } catch {
      setItems([]);
    }
  }, [metricName, start, end]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const add = useCallback(
    async (bucketStart: string, note: string): Promise<Annotation | null> => {
      try {
        const created = await postAnnotation({
          metric_name: metricName,
          bucket_start: bucketStart,
          note,
        });
        await reload();
        return created;
      } catch {
        setError(getActiveStrings().errorGeneric);
        return null;
      }
    },
    [metricName, reload]
  );

  const remove = useCallback(
    async (id: number): Promise<boolean> => {
      try {
        await deleteAnnotation(id);
        await reload();
        return true;
      } catch {
        setError(getActiveStrings().errorGeneric);
        return false;
      }
    },
    [reload]
  );

  return { items, error, add, remove, reload };
}
