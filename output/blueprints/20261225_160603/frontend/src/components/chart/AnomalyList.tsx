import { AlertTriangle } from 'lucide-react';
import { useLanguage, useUi } from '../../hooks/useLanguage';
import { formatNumber } from '../../lib/date';
import { formatTemplate } from '../../lib/glossary';
import type { Anomaly } from '../../lib/types';
import { Badge } from '../ui/Badge';

interface AnomalyListProps {
  anomalies: Anomaly[];
  unit: string;
}

export function AnomalyList({ anomalies, unit }: AnomalyListProps) {
  const ui = useUi();
  const { language } = useLanguage();
  const heading = formatTemplate(ui.anomalyHeading, { n: anomalies.length });
  return (
    <section
      className="hmv-anomalies"
      data-testid="anomaly-list"
      aria-label={heading}
    >
      <h2 className="hmv-section-title">{heading}</h2>
      {anomalies.length === 0 ? (
        <div className="hmv-empty" data-testid="anomaly-empty">
          {ui.anomalyEmpty}
        </div>
      ) : (
        <ul className="hmv-anomaly-list">
          {anomalies.map((anomaly) => (
            <li
              key={`${anomaly.bucket_start}-${anomaly.rule}`}
              data-testid="anomaly-item"
              className="hmv-anomaly-item"
            >
              <AlertTriangle className="hmv-icon hmv-anomaly-item__icon" size={16} strokeWidth={2} aria-hidden="true" />
              <span className="hmv-mono hmv-anomaly-item__date">{anomaly.bucket_start}</span>
              <span className="hmv-mono hmv-anomaly-item__value">
                {formatNumber(anomaly.value, unit, language)}
              </span>
              <Badge variant="rule">{anomaly.rule}</Badge>
              <span className="hmv-mono hmv-anomaly-item__baseline">
                {ui.anomalyBaseline} median {formatNumber(anomaly.baseline_median, unit, language)} · p95{' '}
                {formatNumber(anomaly.baseline_p95, unit, language)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
