// Package resource menangani CallResource request dari Grafana.
// Proxy GET /api/v1/metrics untuk dropdown dinamis
package plugin

// CallResourceResponse adalah response dari CallResource
type CallResourceResponse struct {
	Resources []ResourceItem `json:"resources"`
}

// ResourceItem adalah satu item dalam dropdown metric
type ResourceItem struct {
	Value string `json:"value"`
	Text  string `json:"text"`
}

// CallResource menjalankan CallResource request.
// Proxy GET /api/v1/metrics untuk mendapatkan list metric yang tersedia.
func CallResource() *CallResourceResponse {
	// TODO: Implement actual HTTP call to /api/v1/metrics
	// Untuk saat ini return sample metrics
	return &CallResourceResponse{
		Resources: []ResourceItem{
			{Value: "cpu_usage", Text: "CPU Usage (%)"},
			{Value: "mem_usage", Text: "Memory Usage (%)"},
			{Value: "disk_io", Text: "Disk I/O"},
		},
	}
}

// ResourceConfig adalah konfigurasi resource untuk QueryEditor
type ResourceConfig struct {
	MetricName     string `json:"metricName"`
	TimeRangeStart string `json:"timeRangeStart"`
	TimeRangeEnd   string `json:"timeRangeEnd"`
	Granularity    string `json:"granularity"`
}
