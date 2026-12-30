// Command plugin adalah helper backend untuk memverifikasi paket plugin Go
// (CheckHealth + CallResource) tanpa grafana-plugin-sdk-go.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"grafana-plugin/pkg/plugin"
)

func main() {
	health := plugin.CheckHealth()
	resources := plugin.CallResource()

	out := map[string]interface{}{
		"plugin":    "gpx_hmviewer_datasource",
		"version":   "1.1.0",
		"health":    health,
		"resources": resources,
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		fmt.Fprintf(os.Stderr, "encode error: %v\n", err)
		os.Exit(1)
	}
}
