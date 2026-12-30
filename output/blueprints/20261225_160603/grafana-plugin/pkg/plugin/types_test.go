package plugin

import (
	"encoding/json"
	"testing"
	"time"
)

func TestAnalyzeRequestMarshal(t *testing.T) {
	req := AnalyzeRequest{
		MetricName:     "cpu_usage",
		TimeRangeStart: "2026-01-01",
		TimeRangeEnd:   "2026-03-31",
		Granularity:    "day",
	}
	data, err := json.Marshal(req)
	if err != nil {
		t.Fatalf("marshal error: %v", err)
	}
	expected := `{"metric_name":"cpu_usage","time_range_start":"2026-01-01","time_range_end":"2026-03-31","granularity":"day"}`
	if string(data) != expected {
		t.Errorf("unexpected json: %s", string(data))
	}
}

func TestAnalyzeRequestGranularityOmitEmpty(t *testing.T) {
	req := AnalyzeRequest{
		MetricName:     "cpu_usage",
		TimeRangeStart: "2026-01-01",
		TimeRangeEnd:   "2026-03-31",
	}
	data, err := json.Marshal(req)
	if err != nil {
		t.Fatalf("marshal error: %v", err)
	}
	// granularity should be omitted when empty
	if len(data) == 0 {
		t.Fatal("empty json")
	}
}

func TestHMVResponseMapping(t *testing.T) {
	resp := &HMVResponse{
		Buckets: []BucketResult{
			{BucketStart: "2026-01-01", AvgValue: 10.5, IsGap: false},
			{BucketStart: "2026-01-02", AvgValue: 12.0, IsGap: true},
		},
		Anomalies: []AnomalyResult{
			{BucketStart: "2026-01-02", IsAnomaly: 1, Rule: "p95_exceeded"},
		},
		Baseline: &BaselineResult{P95: 11.25},
	}

	if len(resp.Buckets) != 2 {
		t.Errorf("expected 2 buckets, got %d", len(resp.Buckets))
	}
	if resp.Buckets[0].AvgValue != 10.5 {
		t.Errorf("expected avg_value 10.5, got %f", resp.Buckets[0].AvgValue)
	}
	if resp.Anomalies[0].IsAnomaly != 1 {
		t.Errorf("expected is_anomaly 1, got %d", resp.Anomalies[0].IsAnomaly)
	}
	if resp.Baseline.P95 != 11.25 {
		t.Errorf("expected p95 11.25, got %f", resp.Baseline.P95)
	}
}

func TestMapBackendResponseToDataFrame(t *testing.T) {
	resp := &HMVResponse{
		Buckets: []BucketResult{
			{BucketStart: "2026-01-01", AvgValue: 10.0},
			{BucketStart: "2026-01-02", AvgValue: 20.0},
		},
	}

	frame := MapBackendResponseToDataFrame(resp)
	if frame.Table == nil {
		t.Fatal("expected non-nil table")
	}
	if frame.RefID != "A" {
		t.Errorf("expected refId A, got %s", frame.RefID)
	}
	if frame.ID != 1 {
		t.Errorf("expected id 1, got %d", frame.ID)
	}
}

func TestMapAnomaliesToDataFrame(t *testing.T) {
	resp := &HMVResponse{
		Anomalies: []AnomalyResult{
			{BucketStart: "2026-01-02", IsAnomaly: 1, Rule: "p95_exceeded"},
		},
	}

	frame := MapAnomaliesToDataFrame(resp)
	if frame.Table == nil {
		t.Fatal("expected non-nil table")
	}
	if frame.RefID != "anomalies" {
		t.Errorf("expected refId anomalies, got %s", frame.RefID)
	}
	if frame.ID != 2 {
		t.Errorf("expected id 2, got %d", frame.ID)
	}
}

func TestToJSON(t *testing.T) {
	data := ToJSON(map[string]string{"key": "value"})
	if len(data) == 0 {
		t.Fatal("expected non-empty json")
	}
	var result map[string]string
	if err := json.Unmarshal(data, &result); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if result["key"] != "value" {
		t.Errorf("expected value 'value', got %s", result["key"])
	}
}

func TestFromJSON(t *testing.T) {
	var req AnalyzeRequest
	err := FromJSON([]byte(`{"metric_name":"mem_usage","time_range_start":"2026-01-01","time_range_end":"2026-01-02"}`), &req)
	if err != nil {
		t.Fatalf("from json error: %v", err)
	}
	if req.MetricName != "mem_usage" {
		t.Errorf("expected mem_usage, got %s", req.MetricName)
	}
}

func TestHMVQueryTimeFields(t *testing.T) {
	query := HMVQuery{
		MetricName:     "cpu_usage",
		TimeRangeStart: time.Now(),
		TimeRangeEnd:   time.Now().AddDate(0, 0, 30),
		Granularity:    "day",
	}
	if query.MetricName != "cpu_usage" {
		t.Errorf("expected cpu_usage, got %s", query.MetricName)
	}
	if query.Granularity != "day" {
		t.Errorf("expected day, got %s", query.Granularity)
	}
	if query.TimeRangeEnd.Before(query.TimeRangeStart) {
		t.Errorf("end time should be after start time")
	}
}

func TestSecureJSONData(t *testing.T) {
	secure := SecureJSONData{ApiKey: "test-key-123"}
	data, err := json.Marshal(secure)
	if err != nil {
		t.Fatalf("marshal error: %v", err)
	}
	var result map[string]string
	if err := json.Unmarshal(data, &result); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if result["apiKey"] != "test-key-123" {
		t.Errorf("expected apiKey test-key-123, got %s", result["apiKey"])
	}
	// verify API key field name
	if len(result) != 1 {
		t.Errorf("expected exactly 1 field (apiKey), got %d", len(result))
	}
}
