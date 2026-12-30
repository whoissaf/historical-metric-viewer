import * as React from "react";

export interface UseQueryOptions {
  resource: string;
  type?: "get" | "post";
  parameters?: Record<string, any>;
  url?: string;
  apiKey?: string;
}

export interface UseQueryResult<T = any> {
  data: T | null;
  isLoading: boolean;
  isError: boolean;
  refetch: () => Promise<void>;
}

/**
 * Fetcher ringan untuk endpoint HM Viewer.
 * @grafana/data v10 tidak mengekspor useQuery, jadi hook ini menyediakan
 * antarmuka serupa tanpa dependensi pada API yang tidak tersedia.
 * Fetch dilakukan saat refetch() dipanggil (lazy).
 */
export function useQuery<T = any>(options: UseQueryOptions): UseQueryResult<T> {
  const [data, setData] = React.useState<T | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);
  const [isError, setIsError] = React.useState(false);

  const paramsKey = JSON.stringify(options.parameters || {});

  const refetch = React.useCallback(async () => {
    setIsLoading(true);
    setIsError(false);
    try {
      const base = (options.url || "http://localhost:8000").replace(/\/$/, "");
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (options.apiKey) {
        headers.Authorization = `Bearer ${options.apiKey}`;
      }
      const res = await fetch(`${base}${options.resource}`, {
        method: (options.type || "get").toUpperCase(),
        headers,
        body: options.type === "post" ? paramsKey : undefined,
      });
      if (!res.ok) {
        throw new Error(`HM Viewer error: ${res.status}`);
      }
      setData(await res.json());
    } catch (_err) {
      setIsError(true);
    } finally {
      setIsLoading(false);
    }
  }, [options.resource, options.type, options.url, options.apiKey, paramsKey]);

  return { data, isLoading, isError, refetch };
}
