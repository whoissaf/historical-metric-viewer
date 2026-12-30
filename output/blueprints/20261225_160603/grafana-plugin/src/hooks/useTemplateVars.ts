import * as React from "react";

export interface TemplateVariable {
  name: string;
  value: string;
  selected: boolean;
  options: Array<{ label: string; value: string }>;
  type: "text" | "interval" | "custom";
}

/**
 * Hook untuk template variables Grafana ($__from, $__to, $metric).
 * Mengambil values dari range picker dan metric dropdown.
 */
export function useTemplateVars(options: {
  from?: string;
  to?: string;
  metric?: string;
  auto: boolean;
}): {
  from: string;
  to: string;
  metric: string;
  setFrom: (val: string) => void;
  setTo: (val: string) => void;
  setMetric: (val: string) => void;
  getOptions: () => Promise<Array<{ label: string; value: string }>>;
} {
  // State untuk template variables
  const [from, setFrom] = React.useState(options.from || "");
  const [to, setTo] = React.useState(options.to || "");
  const [metric, setMetric] = React.useState(options.metric || "");

  // Fetch available metrics untuk dropdown $metric
  const getOptions = async (): Promise<Array<{ label: string; value: string }>> => {
    try {
      const res = await fetch("http://localhost:8000/api/v1/metrics", {
        method: "GET",
        headers: { "Content-Type": "application/json" },
      });
      if (res.ok) {
        const data = await res.json();
        const metrics = Array.isArray(data) ? data : data?.metrics || [];
        return metrics.map((m: any) => ({
          label: m.metric_name,
          value: m.metric_name,
        }));
      }
    } catch (e) {
      console.error("Failed to fetch metrics:", e);
    }

    return [];
  };

  return {
    from,
    to,
    metric,
    setFrom: (val: string) => setFrom(val),
    setTo: (val: string) => setTo(val),
    setMetric: (val: string) => setMetric(val),
    getOptions,
  };
}