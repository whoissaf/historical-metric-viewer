import * as React from "react";
import { Button } from "@grafana/ui";

interface QueryEditorProps {
  onQueryChange: (query: any) => void;
  initialQuery?: any;
  availableMetrics: string[];
}

interface QueryFormValues {
  metric: string;
  from: string;
  to: string;
  granularity: string;
}

export const QueryEditor: React.FC<QueryEditorProps> = ({
  onQueryChange,
  initialQuery,
  availableMetrics = [],
}) => {
  const [values, setValues] = React.useState<QueryFormValues>({
    metric: initialQuery?.metric || "",
    from: initialQuery?.from || "",
    to: initialQuery?.to || "",
    granularity: initialQuery?.granularity || "day",
  });

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    onQueryChange({
      ...values,
      selectedMetric: values.metric,
    });
  };

  const validate = (): boolean => {
    if (!values.metric) return false;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(values.from)) return false;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(values.to)) return false;
    if (!["day", "week"].includes(values.granularity)) return false;
    return true;
  };

  return (
    <form onSubmit={onSubmit}>
      <div>
        <label>Metric</label>
        <select
          value={values.metric}
          onChange={(e) => setValues({ ...values, metric: e.target.value })}
        >
          <option value="">-- pilih metrik --</option>
          {availableMetrics.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label>Start Date</label>
        <input
          type="date"
          value={values.from}
          onChange={(e) => setValues({ ...values, from: e.currentTarget.value })}
        />
      </div>

      <div>
        <label>End Date</label>
        <input
          type="date"
          value={values.to}
          onChange={(e) => setValues({ ...values, to: e.currentTarget.value })}
        />
      </div>

      <div>
        <label>Granularity</label>
        <select
          value={values.granularity}
          onChange={(e) => setValues({ ...values, granularity: e.target.value })}
        >
          <option value="day">Day</option>
          <option value="week">Week</option>
        </select>
      </div>

      <Button type="submit" disabled={!validate()}>
        Run Query
      </Button>
    </form>
  );
};
