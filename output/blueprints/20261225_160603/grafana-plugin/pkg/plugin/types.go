// Package plugin defines Go types for HM Viewer Grafana datasource plugin.
// Mapping dari HM Viewer backend ke Grafana DataSource API types.

package plugin

import (
	"encoding/json"
	"time"
)

// HMVQuery adalah payload dari Grafana untuk query data.
// Disesuaikan dengan POST /api/v1/analyze
type HMVQuery struct {
	MetricName     string    `json:"metricName"`
	TimeRangeStart time.Time `json:"timeRangeStart"`
	TimeRangeEnd   time.Time `json:"timeRangeEnd"`
	Granularity    string    `json:"granularity"` // "day" | "week"
}

// AnalyzeRequest adalah request ke backend HM Viewer
type AnalyzeRequest struct {
	MetricName     string `json:"metric_name"`
	TimeRangeStart string `json:"time_range_start"`
	TimeRangeEnd   string `json:"time_range_end"`
	Granularity    string `json:"granularity,omitempty"`
}

// HMVResponse adalah response dari backend, di-mapping ke DataFrame
type HMVResponse struct {
	Buckets   []BucketResult  `json:"buckets"`
	Anomalies []AnomalyResult `json:"anomalies"`
	Baseline  *BaselineResult `json:"baseline,omitempty"`
}

// BucketResult adalah satu baris data di DataFrame
type BucketResult struct {
	BucketStart string  `json:"bucket_start"`
	AvgValue    float64 `json:"avg_value"`
	IsGap       bool    `json:"is_gap"`
}

// AnomalyResult adalah data anomaly untuk frame kedua
type AnomalyResult struct {
	BucketStart string `json:"bucket_start"`
	IsAnomaly   int    `json:"is_anomaly"`
	Rule        string `json:"rule"`
}

// BaselineResult adalah baseline info untuk threshold line
type BaselineResult struct {
	P95 float64 `json:"p95"`
}

// SecureJSONData adalah data yang disimpan di secureJsonData Grafana
type SecureJSONData struct {
	ApiKey string `json:"apiKey"`
}

// PluginConfig adalah konfigurasi plugin dari plugin.json
type PluginConfig struct {
	Name        string `json:"name"`
	Description string `json:"description"`
	Metrics     bool   `json:"metrics"`
	Searchable  bool   `json:"searchable"`
	BuiltIn     bool   `json:"builtIn"`
}

// DataFrameWrapper adalah wrapper untuk Grafana DataFrame
type DataFrameWrapper struct {
	ID        int64
	RefID     string
	Table     interface{}
	MaxColumn int
}

// QueryResult adalah hasil query untuk ditampilkan di panel
type QueryResult struct {
	DataFrame interface{}
	Error     error
}

// MapBackendResponseToDataFrame memetakan response dari HM Viewer backend
// ke Grafana DataFrame format.
func MapBackendResponseToDataFrame(resp *HMVResponse) *DataFrameWrapper {
	// Buat DataFrame dengan kolom Time dan Value
	cols := []string{"time", "value"}
	colTypes := []string{"time", "float"}

	rows := make([][]interface{}, len(resp.Buckets))
	for i, b := range resp.Buckets {
		rows[i] = []interface{}{
			b.BucketStart,
			b.AvgValue,
		}
	}

	return &DataFrameWrapper{
		ID:        1,
		RefID:     "A",
		Table:     map[string]interface{}{"columns": cols, "types": colTypes, "rows": rows},
		MaxColumn: len(cols),
	}
}

// MapAnomaliesToDataFrame memetakan anomaly results menjadi frame kedua
func MapAnomaliesToDataFrame(resp *HMVResponse) *DataFrameWrapper {
	cols := []string{"time", "is_anomaly", "rule"}
	colTypes := []string{"time", "float", "string"}

	rows := make([][]interface{}, len(resp.Anomalies))
	for i, a := range resp.Anomalies {
		rows[i] = []interface{}{
			a.BucketStart,
			float64(a.IsAnomaly),
			a.Rule,
		}
	}

	return &DataFrameWrapper{
		ID:        2,
		RefID:     "anomalies",
		Table:     map[string]interface{}{"columns": cols, "types": colTypes, "rows": rows},
		MaxColumn: len(cols),
	}
}

// ToJSON marshal struct ke JSON
func ToJSON(v interface{}) []byte {
	data, err := json.Marshal(v)
	if err != nil {
		return []byte("{}")
	}
	return data
}

// FromJSON unmarshal JSON ke struct
func FromJSON(data []byte, v interface{}) error {
	return json.Unmarshal(data, v)
}
