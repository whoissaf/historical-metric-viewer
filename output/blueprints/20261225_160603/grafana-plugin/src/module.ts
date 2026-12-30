// Module registration for HM Viewer Grafana datasource plugin.
// Mendaftarkan plugin ke Grafana melalui DataSourcePlugin (@grafana/data).

import { DataSourcePlugin } from '@grafana/data';
import { HMVDataSource, HMVQuery, HMVSettings, mapBackendResponseToDataFrames } from './datasource';
import { ConfigEditor } from './components/ConfigEditor';
import { QueryEditor } from './components/QueryEditor';

export const plugin = new DataSourcePlugin<HMVDataSource, HMVQuery, HMVSettings>(HMVDataSource)
  .setConfigEditor(ConfigEditor as any)
  .setQueryEditor(QueryEditor as any);

// Alias kompatibilitas untuk kode lama
export const pluginDescriptor = plugin;
export { HMVDataSource, mapBackendResponseToDataFrames };
