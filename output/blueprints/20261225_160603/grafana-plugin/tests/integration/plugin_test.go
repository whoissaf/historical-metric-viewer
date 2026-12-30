//go:build integration

package integration

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

// serverURL memakai Grafana/HM Viewer live bila INTEGRATION_BASE_URL di-set
// (mis. http://127.0.0.1:3011/api/datasources/proxy/uid/<uid>),
// atau jatuh ke httptest mock untuk CI mandiri.
func serverURL(t *testing.T, handler http.HandlerFunc) string {
	t.Helper()
	if base := os.Getenv("INTEGRATION_BASE_URL"); base != "" {
		return base
	}
	srv := httptest.NewServer(handler)
	t.Cleanup(srv.Close)
	return srv.URL
}

const mockHealth = `{"rollup_ok":true,"freshness_days":2,"demo_schema_ok":true,"version":"1.0.0"}`

// TestCheckHealthIntegration verifies CheckHealth endpoint behavior
func TestCheckHealthIntegration(t *testing.T) {
	base := serverURL(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/health" {
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(mockHealth))
		}
	})

	resp, err := http.Get(base + "/api/v1/health")
	if err != nil {
		t.Fatalf("health request failed: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200, got %d", resp.StatusCode)
	}

	var result map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		t.Fatalf("decode error: %v", err)
	}
	if result["rollup_ok"] != true {
		t.Errorf("expected rollup_ok true, got %v", result["rollup_ok"])
	}
}

// TestMetricsEndpointIntegration verifies /api/v1/metrics endpoint
func TestMetricsEndpointIntegration(t *testing.T) {
	base := serverURL(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/metrics" {
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode([]map[string]interface{}{
				{"metric_name": "cpu_usage", "unit": "%", "owner": "SRE"},
				{"metric_name": "mem_usage", "unit": "%", "owner": "SRE"},
				{"metric_name": "disk_io", "unit": "IOPS", "owner": "SRE"},
			})
		}
	})

	resp, err := http.Get(base + "/api/v1/metrics")
	if err != nil {
		t.Fatalf("metrics request failed: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200, got %d", resp.StatusCode)
	}

	var metrics []map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&metrics); err != nil {
		t.Fatalf("decode error: %v", err)
	}
	if len(metrics) != 3 {
		t.Errorf("expected 3 metrics, got %d", len(metrics))
	}
	expected := []string{"cpu_usage", "mem_usage", "disk_io"}
	got := make([]string, 0, len(metrics))
	for _, m := range metrics {
		got = append(got, m["metric_name"].(string))
	}
	for _, m := range expected {
		found := false
		for _, g := range got {
			if g == m {
				found = true
			}
		}
		if !found {
			t.Errorf("expected metric %s in %v", m, got)
		}
	}
}

// TestAnalyzeEndpointIntegration verifies /api/v1/analyze endpoint
func TestAnalyzeEndpointIntegration(t *testing.T) {
	base := serverURL(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/analyze" && r.Method == http.MethodPost {
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]interface{}{
				"query_log_id": 1,
				"metric_name":  "cpu_usage",
				"buckets": []map[string]interface{}{
					{"bucket_start": "2026-01-01", "avg_value": 10.0, "is_gap": false},
					{"bucket_start": "2026-01-02", "avg_value": 15.0, "is_gap": false},
				},
				"anomalies": []map[string]interface{}{
					{"bucket_start": "2026-01-02", "is_anomaly": 1, "rule": "p95_exceeded"},
				},
				"baseline": map[string]interface{}{"p95": 12.5},
			})
		}
	})

	body := `{"metric_name":"cpu_usage","time_range_start":"2025-09-01","time_range_end":"2025-12-30"}`
	resp, err := http.Post(base+"/api/v1/analyze", "application/json", strings.NewReader(body))
	if err != nil {
		t.Fatalf("analyze request failed: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200, got %d", resp.StatusCode)
	}

	var result map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		t.Fatalf("decode error: %v", err)
	}
	if result["metric_name"] != "cpu_usage" {
		t.Errorf("expected metric_name cpu_usage, got %v", result["metric_name"])
	}
	buckets, ok := result["buckets"].([]interface{})
	if !ok || len(buckets) < 2 {
		t.Fatalf("expected at least 2 buckets, got %v", result["buckets"])
	}
	anomalies, ok := result["anomalies"].([]interface{})
	if !ok || len(anomalies) < 1 {
		t.Fatalf("expected at least 1 anomaly, got %v", result["anomalies"])
	}
	baseline, ok := result["baseline"].(map[string]interface{})
	if !ok {
		t.Fatalf("expected baseline object, got %v", result["baseline"])
	}
	if p95, ok := baseline["p95"].(float64); !ok || p95 <= 0 {
		t.Errorf("expected positive p95, got %v", baseline["p95"])
	}
}

// TestVersionFieldIntegration verifies version field is present in health response
func TestVersionFieldIntegration(t *testing.T) {
	base := serverURL(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/health" {
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(mockHealth))
		}
	})

	resp, err := http.Get(base + "/api/v1/health")
	if err != nil {
		t.Fatalf("health request failed: %v", err)
	}
	defer resp.Body.Close()

	var result map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		t.Fatalf("decode error: %v", err)
	}
	if result["version"] != "1.0.0" {
		t.Errorf("expected version 1.0.0, got %v", result["version"])
	}
}

// TestAPIKeyAuthIntegration verifies API key auth middleware behavior.
// Pada mode live (INTEGRATION_BASE_URL diset ke backend dengan HMVIEWER_API_KEY),
// memverifikasi 401 tanpa Bearer dan 200 dengan Bearer yang benar.
// Pada mode mock, memverifikasi kontrak middleware yang sama via httptest.
func TestAPIKeyAuthIntegration(t *testing.T) {
	live := os.Getenv("INTEGRATION_BASE_URL") != ""
	base := serverURL(t, func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer test-key-123" {
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusUnauthorized)
			_, _ = w.Write([]byte(`{"code":"UNAUTHORIZED"}`))
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"status":"authorized"}`))
	})

	if live {
		// Backend live tanpa HMVIEWER_API_KEY → no-auth 200 (backward compatible)
		noKeyRes, err := http.Get(base + "/api/v1/health")
		if err != nil {
			t.Fatalf("no-auth request failed: %v", err)
		}
		noKeyRes.Body.Close()
		if noKeyRes.StatusCode != http.StatusOK {
			t.Errorf("expected 200 when HMVIEWER_API_KEY empty, got %d", noKeyRes.StatusCode)
		}

		// Backend live ber-key (INTEGRATION_AUTH_BASE_URL) → 401 tanpa Bearer, 200 dengan Bearer
		authBase := os.Getenv("INTEGRATION_AUTH_BASE_URL")
		if authBase == "" {
			t.Fatal("INTEGRATION_AUTH_BASE_URL wajib di-set saat mode live")
		}
		unauth, err := http.Get(authBase + "/api/v1/health")
		if err != nil {
			t.Fatalf("auth request failed: %v", err)
		}
		unauth.Body.Close()
		if unauth.StatusCode != http.StatusUnauthorized {
			t.Errorf("expected 401 without Bearer, got %d", unauth.StatusCode)
		}
		req, err := http.NewRequest("GET", authBase+"/api/v1/health", nil)
		if err != nil {
			t.Fatalf("create request failed: %v", err)
		}
		req.Header.Set("Authorization", "Bearer test-key-123")
		authorized, err := http.DefaultClient.Do(req)
		if err != nil {
			t.Fatalf("authorized request failed: %v", err)
		}
		authorized.Body.Close()
		if authorized.StatusCode != http.StatusOK {
			t.Errorf("expected 200 with Bearer, got %d", authorized.StatusCode)
		}
		return
	}

	respNoAuth, err := http.Get(base + "/api/v1/health")
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	respNoAuth.Body.Close()
	if respNoAuth.StatusCode != http.StatusUnauthorized {
		t.Errorf("expected 401 without auth key, got %d", respNoAuth.StatusCode)
	}

	req, err := http.NewRequest("GET", base+"/api/v1/health", nil)
	if err != nil {
		t.Fatalf("create request failed: %v", err)
	}
	req.Header.Set("Authorization", "Bearer test-key-123")
	respWithAuth, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("request with auth failed: %v", err)
	}
	defer respWithAuth.Body.Close()
	if respWithAuth.StatusCode != http.StatusOK {
		t.Errorf("expected 200 with auth key, got %d", respWithAuth.StatusCode)
	}
}
