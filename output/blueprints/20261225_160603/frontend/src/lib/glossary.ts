/**
 * Satu sumber istilah & string UI (PRD Frontend Bab 13, spec.txt Fase 1b).
 * Setiap string yang tampil ke pengguna diambil dari berkas ini.
 */
export const UI = {
  appName: 'Historical Metric Viewer',
  datasetBadge: 'Dataset Sampel',
  datasetTooltip: 'Data seed untuk demo, bukan data produksi.',
  freshnessTooltipOk: 'Bucket terakhir: {date}',
  freshnessTooltipWarn: 'Data mungkin tidak terbaru. Bucket terakhir: {date}',
  freshnessTooltipBlock: 'Data terlalu lama. Analisis diblokir. Bucket terakhir: {date}',
  freshnessTooltipUnavailable: 'Freshness tidak tersedia.',
  freshnessToday: 'Fresh · hari ini',
  freshnessOk: 'Fresh · {n} hari lalu',
  freshnessWarn: 'Stale · {n} hari lalu',
  freshnessBlock: 'Blocked · {n} hari lalu',
  freshnessUnavailable: 'Freshness tidak tersedia',

  stepInput: 'Input',
  stepAnalyze: 'Analyze',
  stepVisual: 'Visual',
  stepLocked: 'Terkunci',
  stepCompleted: 'Selesai',
  footerSource: 'Sumber: MetricRollup · Dataset Sampel · Anomaly rule-based',

  inputTitle: 'Pilih metrik dan rentang waktu',
  metricLabel: 'Metric',
  metricPlaceholder: 'Pilih Metric',
  metricHelperDefault: 'Pilih satu Metric dari allowlist.',
  timeRangeLabel: 'Time range',
  timeRangeStartLabel: 'Tanggal mulai',
  timeRangeEndLabel: 'Tanggal akhir',
  timeRangeHelper: 'Min 90 hari · Max 365 hari',
  granularityLabel: 'Granularity',
  granularityValue: 'Day (fixed di v1)',
  analyzeCta: 'Analyze',
  previewTitle: 'Pratinjau input',
  durationLabel: 'Durasi',
  emptyValue: '—',
  rangeMinError: 'Min 90 hari',
  rangeMaxError: 'Max 365 hari',
  rangeOrderError: 'Rentang tidak valid: tanggal mulai tidak boleh setelah tanggal akhir',
  rangeIncompleteError: 'Pilih tanggal mulai dan tanggal akhir.',
  metricsEmpty: 'Belum ada metrik di allowlist.',
  metricsFailed: 'Gagal memuat daftar metrik. Coba lagi.',
  freshnessBlockBanner: 'Data terakhir >30 hari lalu. Analisis diblokir.',

  analyzeTitle: 'Menganalisis…',
  checklistValidation: 'Validasi input',
  checklistRollup: 'Query MetricRollup',
  checklistBaseline: 'Menghitung Baseline & Anomaly',
  errorInvalidMetric: 'Metrik tidak dikenal.',
  errorInvalidRange: 'Rentang tidak valid. Min 90, max 365 hari.',
  errorNoData: 'Tidak ada data di rentang ini.',
  errorFreshnessBlock: 'Data terlalu lama (>30 hari). Analisis diblokir.',
  errorServer: 'Terjadi kesalahan server.',
  errorTimeout: 'Analisis timeout. Coba lagi.',
  errorNetwork: 'Tidak dapat terhubung ke server.',
  errorGeneric: 'Analisis gagal. Coba lagi.',
  retry: 'Coba lagi',
  backToInput: 'Kembali ke Input',

  summaryBuckets: '{n} buckets',
  summaryBaseline: 'Baseline median {median} · p95 {p95} · {n} Anomaly',
  resultSourceTooltip: 'Sumber: rollup.metrics_daily · Audit: demo.query_log #{id} / demo.anomaly_result',
  chartSummary: 'Chart {metric} dari {start} sampai {end}. Baseline median {median}, Baseline p95 {p95}. {n} Anomaly.',
  chartNoData: 'no data',
  chartTooltipDate: '{date}',
  chartTooltipValue: 'avg_value',
  chartTooltipBaselineMedian: 'baseline_median',
  chartTooltipBaselineP95: 'baseline_p95',
  chartTooltipRule: 'rule',
  chartTooltipSample: 'sample_count',
  chartFocusHelp: 'Fokus pada marker Anomaly atau gap untuk membaca detail bucket.',
  anomalySingular: 'Anomaly',
  anomalyHeading: 'Anomaly ({n})',
  anomalyEmpty: 'Tidak ada Anomaly pada rentang ini.',
  anomalyBaseline: 'baseline',
  narrationHeading: 'Narration',
  copyUrl: 'Salin URL',
  newAnalysis: 'Analisis lain',
  toastUrlCopied: 'URL disalin ke clipboard',
  toastReset: 'Analisis direset',
  toastCopyFailed: 'Gagal menyalin URL.',
} as const;

export const GLOSSARY = {
  datasetLabel: 'sample_dataset',
  rules: {
    p95Exceeded: 'p95_exceeded',
    stddev2x: 'stddev_2x',
  },
  ranges: {
    minDays: 90,
    maxDays: 365,
  },
  freshness: {
    warningDays: 7,
    blockDays: 30,
  },
  /** Satuan ditampilkan hanya bila diketahui dari deskripsi allowlist. */
  metricUnits: {
    cpu_usage: '%',
    mem_usage: '%',
    disk_io: 'ops/s',
  } as Record<string, string>,
} as const;

export const FORBIDDEN_TERMS = [
  'real-time',
  'live',
  'production',
  'ai-powered',
  'smart',
  'insight',
  'root cause',
  'corruption',
  'spike',
  'outlier',
  'normal',
  'typical',
] as const;

export function formatTemplate(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) =>
    key in values ? String(values[key]) : `{${key}}`
  );
}
