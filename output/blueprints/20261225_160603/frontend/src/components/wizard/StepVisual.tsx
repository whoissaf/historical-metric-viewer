import { AlertTriangle, Copy, Info, RefreshCw } from 'lucide-react';
import { AnomalyList } from '../chart/AnomalyList';
import { LineChart } from '../chart/LineChart';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Tooltip } from '../ui/Tooltip';
import { formatNumber } from '../../lib/date';
import { formatTemplate, GLOSSARY, UI } from '../../lib/glossary';
import type { AnalyzeResponse } from '../../lib/types';

interface StepVisualProps {
  result: AnalyzeResponse;
  onCopyUrl: () => void;
  onNewAnalysis: () => void;
}

export function StepVisual({ result, onCopyUrl, onNewAnalysis }: StepVisualProps) {
  const unit = GLOSSARY.metricUnits[result.metric_name] ?? '';
  const bucketCount = result.buckets.length;
  const anomalyCount = result.anomalies.length;
  const summary = formatTemplate(UI.summaryBaseline, {
    median: formatNumber(result.baseline.median, unit),
    p95: formatNumber(result.baseline.p95, unit),
    n: anomalyCount,
  });

  return (
    <section className="hmv-step hmv-visual" data-testid="step-3-content" aria-labelledby="step-visual-title">
      <div className="hmv-card hmv-result-card">
        <div className="hmv-result-header" data-testid="result-header">
          <div className="hmv-result-header__top">
            <h1 className="hmv-display hmv-mono" id="step-visual-title">
              {result.metric_name}
            </h1>
            <Tooltip
              content={formatTemplate(UI.resultSourceTooltip, { id: result.query_log_id })}
              align="end"
              focusable={false}
            >
              <Info size={16} strokeWidth={2} aria-hidden="true" />
            </Tooltip>
          </div>
          <p className="hmv-result-header__meta hmv-mono">
            {result.time_range.start} → {result.time_range.end} ·{' '}
            {formatTemplate(UI.summaryBuckets, { n: bucketCount })}
          </p>
          <div className="hmv-result-header__summary">
            <p data-testid="result-baseline">{summary}</p>
            {anomalyCount > 0 && (
              <Badge variant="anomaly" icon={<AlertTriangle size={14} strokeWidth={2} />}>
                {formatTemplate(UI.anomalyHeading, { n: anomalyCount })}
              </Badge>
            )}
          </div>
        </div>

        <div className="hmv-chart-render">
          <LineChart
            metricName={result.metric_name}
            buckets={result.buckets}
            baseline={result.baseline}
            anomalies={result.anomalies}
            unit={unit}
          />
        </div>

        <AnomalyList anomalies={result.anomalies} unit={unit} />

        {result.narration ? (
          <section className="hmv-narration" data-testid="narration-panel" aria-label={UI.narrationHeading}>
            <h2 className="hmv-section-title">{UI.narrationHeading}</h2>
            <p>{result.narration}</p>
          </section>
        ) : null}

        {import.meta.env.VITE_PILOT_FEEDBACK === 'true' && (
          <div className="hmv-pilot-feedback" data-testid="feedback-aha" />
        )}

        <div className="hmv-result-actions">
          <Button
            variant="ghost"
            testId="copy-url-button"
            icon={<Copy size={16} strokeWidth={2} />}
            onClick={onCopyUrl}
          >
            {UI.copyUrl}
          </Button>
          <Button
            variant="secondary"
            testId="new-analysis-button"
            icon={<RefreshCw size={16} strokeWidth={2} />}
            onClick={onNewAnalysis}
          >
            {UI.newAnalysis}
          </Button>
        </div>
      </div>
    </section>
  );
}
