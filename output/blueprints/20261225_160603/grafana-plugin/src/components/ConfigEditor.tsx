import * as React from "react";
import { Button } from "@grafana/ui";

interface ConfigEditorProps {
  /** Prop standar Grafana DataSourcePlugin.setConfigEditor */
  options?: any;
  onOptionsChange?: (options: any) => void;
  /** Kompatibilitas untuk pemakaian mandiri / unit test */
  initialConfig?: any;
  onConfigChange?: (config: any) => void;
}

interface ConfigFormValues {
  url: string;
  apiKey: string;
  timeout: number;
}

export const ConfigEditor: React.FC<ConfigEditorProps> = ({
  options,
  onOptionsChange,
  initialConfig,
  onConfigChange,
}) => {
  const initial = initialConfig ?? options?.jsonData ?? {};
  const [values, setValues] = React.useState<ConfigFormValues>({
    url: initial.url || "",
    apiKey: initial.apiKey || options?.secureJsonData?.apiKey || "",
    timeout: initial.timeout || 30,
  });

  const [errors, setErrors] = React.useState<Partial<Record<keyof ConfigFormValues, string>>>({});

  const validate = (): boolean => {
    const newErrors: Partial<Record<keyof ConfigFormValues, string>> = {};
    if (!values.url) newErrors.url = "URL is required";
    setErrors(newErrors);
    return !newErrors.url;
  };

  const save = () => {
    if (!validate()) return;
    if (onOptionsChange) {
      onOptionsChange({
        ...(options || {}),
        jsonData: {
          ...(options?.jsonData || {}),
          url: values.url,
          timeout: values.timeout,
        },
        secureJsonData: {
          ...(options?.secureJsonData || {}),
          ...(values.apiKey ? { apiKey: values.apiKey } : {}),
        },
      });
    }
    if (onConfigChange) {
      onConfigChange(values);
    }
  };

  const onSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    save();
  };

  return (
    <form onSubmit={onSubmit}>
      <div>
        <label>HM Viewer URL</label>
        <input
          type="text"
          placeholder="http://localhost:8000"
          value={values.url}
          onChange={(e) => setValues({ ...values, url: e.currentTarget.value })}
        />
        {errors.url && <div role="alert">{errors.url}</div>}
      </div>

      <div>
        <label>API Key</label>
        <input
          type="password"
          placeholder="Enter API key (optional for local dev)"
          value={values.apiKey}
          onChange={(e) => setValues({ ...values, apiKey: e.currentTarget.value })}
        />
        <small>Kosongkan untuk local development (tanpa auth); disimpan di secureJsonData</small>
      </div>

      <div>
        <label>Timeout (seconds)</label>
        <input
          type="number"
          min={1}
          value={values.timeout}
          onChange={(e) =>
            setValues({ ...values, timeout: parseInt(e.currentTarget.value, 10) || 30 })
          }
        />
        {errors.timeout && <div role="alert">{errors.timeout}</div>}
        <small>Waktu tunggu respons dari HM Viewer (default: 30)</small>
      </div>

      <Button type="submit" onClick={save} disabled={!values.url}>
        Save & Test
      </Button>
    </form>
  );
};
