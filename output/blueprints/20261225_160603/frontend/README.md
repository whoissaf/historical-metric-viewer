# Historical Metric Viewer — Frontend v1

Implementasi penuh `prd-frontend.md` (wizard 3 langkah terkunci, chart + Anomaly rule-based, URL state share).

## Menjalankan

Backend FastAPI harus aktif di `http://127.0.0.1:8000` (Vite mem-proxy `/api` ke backend).

```bash
npm install
npm run dev       # http://127.0.0.1:5173
npm test          # 7 unit test (validasi TimeRange, Freshness, glossary)
npm run build     # typecheck + production build ke dist/
npm run preview   # http://127.0.0.1:4173
```

## Struktur

Mengikuti Bab 13 PRD: `src/app/` (layout + orchestrator), `src/components/{ui,wizard,chart,layout}`, `src/lib/{tokens.css,glossary.ts,api.ts,types.ts,date.ts}`, `src/hooks/`.

- Seluruh string UI berasal dari `src/lib/glossary.ts`; seluruh token dari `src/lib/tokens.css`.
- URL state: `?metric_name=...&time_range_start=...&time_range_end=...&query_log_id=...`; refresh memulihkan Step 3 lewat `GET /api/v1/analyze/{id}` (idempoten).
- StepVisual dimuat lazy agar Step 1 tetap ringan (bundle awal ~175 KB).
