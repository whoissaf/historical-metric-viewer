import { UI } from '../../lib/glossary';

const TERMS = [
  ['MetricRollup', 'Agregat per bucket (day) untuk 1 metrik.'],
  ['Bucket', 'Satu titik waktu (1 hari di v1).'],
  ['Granularity', 'day di v1; hour ditunda.'],
  ['Freshness', 'now - max(bucket_start).'],
  ['Baseline', 'Median dan p95 dari seluruh bucket dalam TimeRange.'],
  ['Anomaly', 'Bucket di luar Baseline ± 2×stddev atau > p95 (rule-based).'],
  ['TimeRange', 'Rentang 90–365 hari di v1.'],
  ['Dataset Sampel', 'Data seed untuk demo, bukan data produksi.'],
] as const;

export function Footer() {
  return (
    <footer className="hmv-footer">
      <div className="hmv-container hmv-footer__inner">
        <p className="hmv-footer__source">{UI.footerSource}</p>
        <details className="hmv-footer__glossary">
          <summary>Glosarium</summary>
          <dl className="hmv-footer__terms">
            {TERMS.map(([term, definition]) => (
              <div key={term}>
                <dt>{term}</dt>
                <dd>{definition}</dd>
              </div>
            ))}
          </dl>
        </details>
      </div>
    </footer>
  );
}
