import { ArrowRight, RefreshCw } from 'lucide-react';
import { Button } from '../ui/Button';
import { DateRangePicker } from '../ui/DateRangePicker';
import { Select } from '../ui/Select';
import { Alert } from '../ui/Alert';
import { formatTemplate, UI } from '../../lib/glossary';
import type { InputSelection, MetricOption } from '../../lib/types';

type MetricsStatus = 'loading' | 'ready' | 'empty' | 'error';

interface StepInputProps {
  metrics: MetricOption[];
  metricsStatus: MetricsStatus;
  onRetryMetrics: () => void;
  selection: InputSelection;
  onChange: (next: InputSelection) => void;
  rangeError: string | null;
  freshnessBlocked: boolean;
  valid: boolean;
  days: number | null;
  onAnalyze: () => void;
}

export function StepInput({
  metrics,
  metricsStatus,
  onRetryMetrics,
  selection,
  onChange,
  rangeError,
  freshnessBlocked,
  valid,
  days,
  onAnalyze,
}: StepInputProps) {
  const metricDisabled = metricsStatus !== 'ready';

  return (
    <section className="hmv-step" data-testid="step-1-content" aria-labelledby="step-input-title">
      <h1 className="hmv-display" id="step-input-title">
        {UI.inputTitle}
      </h1>

      <div className="hmv-input-grid">
        <div className="hmv-card hmv-form-card">
          {freshnessBlocked && (
            <Alert
              variant="warning"
              testId="freshness-block-banner"
              description={UI.freshnessBlockBanner}
            />
          )}

          {metricsStatus === 'error' && (
            <Alert
              variant="error"
              testId="step-1-error"
              description={UI.metricsFailed}
              action={
                <Button
                  variant="secondary"
                  testId="retry-metrics-button"
                  icon={<RefreshCw size={16} strokeWidth={2} />}
                  onClick={onRetryMetrics}
                >
                  {UI.retry}
                </Button>
              }
            />
          )}

          {metricsStatus === 'empty' && (
            <Alert variant="info" testId="step-1-error" description={UI.metricsEmpty} />
          )}

          <Select
            label={UI.metricLabel}
            options={metrics}
            value={selection.metricName}
            onChange={(metricName) => onChange({ ...selection, metricName })}
            helperText={UI.metricHelperDefault}
            disabled={metricDisabled}
            testId="metric-select"
            helperTestId="metric-description"
          />

          <DateRangePicker
            label={UI.timeRangeLabel}
            startLabel={UI.timeRangeStartLabel}
            endLabel={UI.timeRangeEndLabel}
            helperText={UI.timeRangeHelper}
            startDate={selection.startDate}
            endDate={selection.endDate}
            onStartChange={(startDate) => onChange({ ...selection, startDate })}
            onEndChange={(endDate) => onChange({ ...selection, endDate })}
            error={rangeError}
            startTestId="range-start"
            endTestId="range-end"
            helperTestId="range-helper"
          />

          <div className="hmv-field hmv-field--static">
            <span className="hmv-field__label">{UI.granularityLabel}</span>
            <p className="hmv-static-value" data-testid="granularity-value">
              {UI.granularityValue}
            </p>
          </div>

          <div className="hmv-form-card__actions">
            <Button
              variant="primary"
              testId="analyze-button"
              disabled={!valid}
              icon={<ArrowRight size={16} strokeWidth={2} />}
              onClick={onAnalyze}
            >
              {UI.analyzeCta}
            </Button>
          </div>
        </div>

        <aside className="hmv-preview" aria-label={UI.previewTitle}>
          <h2 className="hmv-preview__title">{UI.previewTitle}</h2>
          <dl className="hmv-preview__list">
            <div>
              <dt>{UI.metricLabel}</dt>
              <dd className={selection.metricName ? 'hmv-mono' : ''}>
                {selection.metricName || UI.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{UI.timeRangeLabel}</dt>
              <dd className="hmv-mono">
                {selection.startDate && selection.endDate
                  ? `${selection.startDate} → ${selection.endDate}`
                  : UI.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{UI.durationLabel}</dt>
              <dd className="hmv-mono">
                {days !== null ? formatTemplate(UI.summaryBuckets, { n: days }) : UI.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{UI.granularityLabel}</dt>
              <dd>{UI.granularityValue}</dd>
            </div>
          </dl>
          <p className="hmv-preview__note">{UI.footerSource}</p>
        </aside>
      </div>
    </section>
  );
}
