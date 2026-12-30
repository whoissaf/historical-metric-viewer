import { ArrowRight, RefreshCw } from 'lucide-react';
import { useLanguage, useUi } from '../../hooks/useLanguage';
import { formatNumber } from '../../lib/date';
import { formatTemplate } from '../../lib/glossary';
import { PRESET_DAYS, presetRange } from '../../lib/preset';
import type { AnomalyConfig, Granularity, InputSelection, MetricOption } from '../../lib/types';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { DateRangePicker } from '../ui/DateRangePicker';
import { Select } from '../ui/Select';
import { Tooltip } from '../ui/Tooltip';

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
  const ui = useUi();
  const { language } = useLanguage();
  const metricDisabled = metricsStatus !== 'ready';
  const selectedMetric = metrics.find((m) => m.metric_name === selection.metricName);
  const unit = selectedMetric?.unit ?? '';
  const owner = selectedMetric?.owner ?? null;
  const config = selection.anomalyConfig ?? {};

  const applyPreset = (presetDays: number) => {
    const { startDate, endDate } = presetRange(presetDays);
    onChange({ ...selection, startDate, endDate });
  };

  const setGranularity = (granularity: Granularity) => {
    onChange({ ...selection, granularity });
  };

  const setConfig = (patch: AnomalyConfig) => {
    const next: AnomalyConfig = { ...config, ...patch };
    if (next.p95_threshold === undefined) delete next.p95_threshold;
    if (next.stddev_multiplier === undefined) delete next.stddev_multiplier;
    onChange({ ...selection, anomalyConfig: Object.keys(next).length > 0 ? next : undefined });
  };

  return (
    <section className="hmv-step" data-testid="step-1-content" aria-labelledby="step-input-title">
      <h1 className="hmv-display" id="step-input-title">
        {ui.inputTitle}
      </h1>

      <div className="hmv-input-grid">
        <div className="hmv-card hmv-form-card">
          {freshnessBlocked && (
            <Alert
              variant="warning"
              testId="freshness-block-banner"
              description={ui.freshnessBlockBanner}
            />
          )}

          {metricsStatus === 'error' && (
            <Alert
              variant="error"
              testId="step-1-error"
              description={ui.metricsFailed}
              action={
                <Button
                  variant="secondary"
                  testId="retry-metrics-button"
                  icon={<RefreshCw size={16} strokeWidth={2} />}
                  onClick={onRetryMetrics}
                >
                  {ui.retry}
                </Button>
              }
            />
          )}

          {metricsStatus === 'empty' && (
            <Alert variant="info" testId="step-1-error" description={ui.metricsEmpty} />
          )}

          <Select
            label={ui.metricLabel}
            options={metrics}
            value={selection.metricName}
            onChange={(metricName) => onChange({ ...selection, metricName })}
            helperText={ui.metricHelperDefault}
            disabled={metricDisabled}
            testId="metric-select"
            helperTestId="metric-description"
          />

          {selectedMetric && (
            <div className="hmv-metric-metadata" data-testid="metric-metadata">
              <p className="hmv-metric-metadata__description" data-testid="metric-metadata-description">
                {selectedMetric.description ?? ''}
              </p>
              <div className="hmv-metric-metadata__facts">
                <span>
                  {ui.metricUnitLabel}: <strong className="hmv-mono">{unit || ui.emptyValue}</strong>
                </span>
                {owner && (
                  <Tooltip
                    content={formatTemplate(ui.metricOwnerTooltip, { owner })}
                    align="start"
                    focusable={false}
                  >
                    <span
                      className="hmv-metric-metadata__owner"
                      data-testid="metric-owner"
                      tabIndex={0}
                      aria-label={formatTemplate(ui.metricOwnerTooltip, { owner })}
                    >
                      {ui.metricOwnerLabel}: <strong className="hmv-mono">{owner}</strong>
                    </span>
                  </Tooltip>
                )}
              </div>
            </div>
          )}

          <div className="hmv-field">
            <span className="hmv-field__label" id="preset-label">
              {ui.presetLabel}
            </span>
            <div className="hmv-preset-buttons" data-testid="preset-buttons" role="group" aria-labelledby="preset-label">
              {PRESET_DAYS.map((presetDays) => (
                <Button
                  key={presetDays}
                  variant="secondary"
                  size="sm"
                  testId={`preset-${presetDays}`}
                  onClick={() => applyPreset(presetDays)}
                >
                  {presetDays}d
                </Button>
              ))}
            </div>
          </div>

          <DateRangePicker
            label={ui.timeRangeLabel}
            startLabel={ui.timeRangeStartLabel}
            endLabel={ui.timeRangeEndLabel}
            helperText={ui.timeRangeHelper}
            startDate={selection.startDate}
            endDate={selection.endDate}
            onStartChange={(startDate) => onChange({ ...selection, startDate })}
            onEndChange={(endDate) => onChange({ ...selection, endDate })}
            error={rangeError}
            startTestId="range-start"
            endTestId="range-end"
            helperTestId="range-helper"
          />

          <div className="hmv-field">
            <span className="hmv-field__label" id="granularity-label">
              {ui.granularityLabel}
            </span>
            <div
              className="hmv-segmented"
              data-testid="granularity-selector"
              role="group"
              aria-labelledby="granularity-label"
            >
              <button
                type="button"
                className={`hmv-segmented__option ${selection.granularity === 'day' ? 'is-selected' : ''}`}
                data-testid="granularity-day"
                aria-pressed={selection.granularity === 'day'}
                onClick={() => setGranularity('day')}
              >
                {ui.granularityDay}
              </button>
              <button
                type="button"
                className={`hmv-segmented__option ${selection.granularity === 'week' ? 'is-selected' : ''}`}
                data-testid="granularity-week"
                aria-pressed={selection.granularity === 'week'}
                onClick={() => setGranularity('week')}
              >
                {ui.granularityWeek}
              </button>
            </div>
          </div>

          <details className="hmv-advanced" data-testid="advanced-section">
            <summary className="hmv-advanced__summary">{ui.advancedToggle}</summary>
            <div className="hmv-advanced__body">
              <p className="hmv-field__helper">{ui.advancedHelper}</p>
              <div className="hmv-advanced__inputs">
                <label className="hmv-field">
                  <span className="hmv-field__label">{ui.p95ThresholdLabel}</span>
                  <input
                    type="number"
                    step="any"
                    className="hmv-input-control"
                    data-testid="p95-threshold"
                    value={config.p95_threshold ?? ''}
                    onChange={(event) =>
                      setConfig({ p95_threshold: event.target.value === '' ? undefined : Number(event.target.value) })
                    }
                  />
                </label>
                <label className="hmv-field">
                  <span className="hmv-field__label">{ui.stddevMultiplierLabel}</span>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="10"
                    className="hmv-input-control"
                    data-testid="stddev-multiplier"
                    value={config.stddev_multiplier ?? ''}
                    onChange={(event) =>
                      setConfig({ stddev_multiplier: event.target.value === '' ? undefined : Number(event.target.value) })
                    }
                  />
                </label>
              </div>
            </div>
          </details>

          <div className="hmv-form-card__actions">
            <Button
              variant="primary"
              testId="analyze-button"
              disabled={!valid}
              icon={<ArrowRight size={16} strokeWidth={2} />}
              onClick={onAnalyze}
            >
              {ui.analyzeCta}
            </Button>
          </div>
        </div>

        <aside className="hmv-preview" aria-label={ui.previewTitle}>
          <h2 className="hmv-preview__title">{ui.previewTitle}</h2>
          <dl className="hmv-preview__list">
            <div>
              <dt>{ui.metricLabel}</dt>
              <dd className={selection.metricName ? 'hmv-mono' : ''}>
                {selection.metricName || ui.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{ui.timeRangeLabel}</dt>
              <dd className="hmv-mono">
                {selection.startDate && selection.endDate
                  ? `${selection.startDate} → ${selection.endDate}`
                  : ui.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{ui.durationLabel}</dt>
              <dd className="hmv-mono">
                {days !== null ? formatTemplate(ui.summaryBuckets, { n: days }, language) : ui.emptyValue}
              </dd>
            </div>
            <div>
              <dt>{ui.granularityLabel}</dt>
              <dd>{selection.granularity === 'week' ? ui.granularityWeek : ui.granularityDay}</dd>
            </div>
            {config.p95_threshold !== undefined && (
              <div>
                <dt>{ui.p95ThresholdLabel}</dt>
                <dd className="hmv-mono">{formatNumber(config.p95_threshold, unit, language)}</dd>
              </div>
            )}
            {config.stddev_multiplier !== undefined && (
              <div>
                <dt>{ui.stddevMultiplierLabel}</dt>
                <dd className="hmv-mono">{formatNumber(config.stddev_multiplier, '', language)}</dd>
              </div>
            )}
          </dl>
          <p className="hmv-preview__note">{ui.footerSource}</p>
        </aside>
      </div>
    </section>
  );
}
