/**
 * Provisioning YAML support for HM Viewer Grafana datasource.
 * Mengizinkan datasource di-provision via YAML tanpa UI click.
 * Seperti dijelaskan di revisi.txt G11.
 */

export interface ProvisioningConfig {
  apiVersion: string;
  kind: string;
  metadata: {
    name: string;
    namespace?: string;
    labels?: Record<string, string>;
  };
  spec: {
    type: string;
    admin:
      | {
          url: string;
          username?: string;
          password?: string;
        }
      | undefined;
    image?: string;
    pullPolicy?: string;
    resources?: {
      limits?: {
        cpu?: string;
        memory?: string;
      };
      requests?: {
        cpu?: string;
        memory?: string;
      };
    };
    datasource: {
      type: string;
      editable: boolean;
      secureJsonData: {
        apiKey: string;
        url: string;
      };
      version?: number;
    };
    tags?: string[];
    hide?: boolean;
  };
}

export const DEFAULT_PROVISIONING_YAML = `apiVersion: integreator.grafana.com/v1alpha1
kind: Datasource
metadata:
  name: historical-metric-viewer
  labels:
    app: hmviewer
spec:
  type: hmviewer-datasource
  editable: false
  secureJsonData:
    apiKey: ""
    url: "http://hmviewer:8000"
tags: []
hide: false
`;

export function generateProvisioningYaml(apiKey: string, url: string): string {
  return `apiVersion: integreator.grafana.com/v1alpha1
kind: Datasource
metadata:
  name: historical-metric-viewer
  labels:
    app: hmviewer
spec:
  type: hmviewer-datasource
  editable: false
  secureJsonData:
    apiKey: "${apiKey}"
    url: "${url}"
tags: []
hide: false
`;
}