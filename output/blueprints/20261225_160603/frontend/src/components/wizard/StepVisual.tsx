import { useState, type FormEvent } from 'react';
import { AlertTriangle, Copy, Download, Info, Plus, RefreshCw, Trash2 } from 'lucide-react';
import { useLanguage, useUi } from '../../hooks/useLanguage';
import { AnomalyList } from '../chart/AnomalyList';
import { LineChart } from '../chart/LineChart';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Tooltip } from '../ui/Tooltip';
import { formatDeltaCount, formatDeltaPct } from '../../lib/compare';
import { buildCsv, csvFilename, downloadCsv } from '../../lib/csv';
import { formatNumber } from '../../lib/date';
import { formatTemplate } from '../../lib/glossary';
import type { AnalyzeResponse, Annotation, CompareResponse } from '../../lib/types';

interface StepVisualProps {
  result: AnalyzeResponse;
  unit: string;
  compareResult: CompareResponse | null;
  compareLoading: boolean;
  showPrevious: boolean;
  onToggleShowPrevious: () => void;
  onCompare: () => void;
  annotations: Annotation[];
  onAddAnnotation: (date: string, note: string) => Promise<void>;
  onDeleteAnnotation: (id: number) => Promise<void>;
  onCopyUrl: () => void;
  onNewAnalysis: () => void;
}

export function StepVisual({
  result,
  unit,
  compareResult,
  compareLoading,
  showPrevious,
  onToggleShowPrevious,
  onCompare,
  annotations,
  onAddAnnotation,
  onDeleteAnnotation,
  onCopyUrl,
  onNewAnalysis,
}: StepVisualProps) {
  const ui = useUi();
  const { language } = useLanguage();
  const [formOpen, setFormOpen] = useState(false);
  const [noteDate, setNoteDate] = useState(result.time_range.start);
  const [noteText, setNoteText] = useState('');

  const bucketCount = result.buckets.length;
  const anomalyCount = result.anomalies.length;
  const summary = formatTemplate(ui.summaryBaseline, {
    median: formatNumber(result.baseline.median, unit, language),
    p95: formatNumber(result.baseline.p95, unit, language),
    n: anomalyCount,
  }, language);

  const handleExport = () => {
    const content = buildCsv(result.buckets, result.anomalies);
    downloadCsv(content, csvFilename(result.metric_name, result.time_range.start, result.time_range.end));
  };

  const handleAnnotationSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!noteDate || !noteText.trim()) return;
    await onAddAnnotation(noteDate, noteText.trim());
    setNoteText('');
    setFormOpen(false);
  };

  return (
    <section className="hmv-step hmv-visual" data-testid="step-3-content" aria-labelledby="step-visual-title">
      <div className="hmv-card hmv-result-card">
        <div className="hmv-result-header" data-testid="result-header">
          <div className="hmv-result-header__top">
            <h1 className="hmv-display hmv-mono" id="step-visual-title">
              {result.metric_name}
            </h1>
            <Tooltip
              content={formatTemplate(ui.resultSourceTooltip, { id: result.query_log_id })}
              align="end"
              focusable={false}
            >
              <Info size={16} strokeWidth={2} aria-hidden="true" />
            </Tooltip>
          </div>
          <p className="hmv-result-header__meta hmv-mono">
            {result.time_range.start} → {result.time_range.end} ·{' '}
            {formatTemplate(ui.summaryBuckets, { n: bucketCount }, language)}
          </p>
          <div className="hmv-result-header__summary">
            <p data-testid="result-baseline">{summary}</p>
            {anomalyCount > 0 && (
              <Badge variant="anomaly" icon={<AlertTriangle size={14} strokeWidth={2} />}>
                {formatTemplate(ui.anomalyHeading, { n: anomalyCount })}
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
            previousBuckets={compareResult?.previous.buckets}
            showPrevious={showPrevious && Boolean(compareResult)}
            annotations={annotations}
          />
        </div>

        <div className="hmv-compare-panel" data-testid="compare-panel">
          <Button
            variant="secondary"
            testId="compare-button"
            loading={compareLoading}
            icon={<Copy size={16} strokeWidth={2} />}
            onClick={onCompare}
          >
            {ui.compareButton}
          </Button>
          {compareResult && (
            <div className="hmv-compare-delta" data-testid="compare-delta">
              <label className="hmv-compare-delta__toggle">
                <input
                  type="checkbox"
                  data-testid="show-previous-toggle"
                  checked={showPrevious}
                  onChange={onToggleShowPrevious}
                />
                <span>{ui.showPreviousToggle}</span>
              </label>
              <dl className="hmv-compare-delta__list">
                <div>
                  <dt>{ui.deltaMedian}</dt>
                  <dd className="hmv-mono" data-testid="delta-median">
                    {formatDeltaPct(compareResult.delta.median_pct)}
                  </dd>
                </div>
                <div>
                  <dt>{ui.deltaP95}</dt>
                  <dd className="hmv-mono" data-testid="delta-p95">
                    {formatDeltaPct(compareResult.delta.p95_pct)}
                  </dd>
                </div>
                <div>
                  <dt>{ui.deltaAnomalies}</dt>
                  <dd className="hmv-mono" data-testid="delta-anomalies">
                    {formatDeltaCount(compareResult.delta.anomaly_count)}
                  </dd>
                </div>
              </dl>
            </div>
          )}
        </div>

        <AnomalyList anomalies={result.anomalies} unit={unit} />

        <section className="hmv-annotations" data-testid="annotation-panel" aria-label={ui.annotationHeading}>
          <div className="hmv-annotations__header">
            <h2 className="hmv-section-title">{ui.annotationHeading}</h2>
            <Button
              variant="secondary"
              size="sm"
              testId="annotation-toggle"
              icon={<Plus size={16} strokeWidth={2} />}
              onClick={() => setFormOpen((open) => !open)}
            >
              {ui.annotationToggle}
            </Button>
          </div>
          {formOpen && (
            <form className="hmv-annotation-form" data-testid="annotation-form" onSubmit={(e) => void handleAnnotationSubmit(e)}>
              <label className="hmv-field">
                <span className="hmv-field__label">{ui.annotationDateLabel}</span>
                <input
                  type="date"
                  className="hmv-input-control"
                  data-testid="annotation-date"
                  value={noteDate}
                  min={result.time_range.start}
                  max={result.time_range.end}
                  onChange={(e) => setNoteDate(e.target.value)}
                  required
                />
              </label>
              <label className="hmv-field">
                <span className="hmv-field__label">{ui.annotationNoteLabel}</span>
                <input
                  type="text"
                  className="hmv-input-control"
                  data-testid="annotation-note"
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  maxLength={500}
                  required
                />
              </label>
              <Button type="submit" variant="primary" testId="annotation-submit">
                {ui.annotationSubmit}
              </Button>
            </form>
          )}
          {annotations.length === 0 ? (
            <div className="hmv-empty" data-testid="annotation-empty">{ui.annotationEmpty}</div>
          ) : (
            <ul className="hmv-annotation-list" data-testid="annotation-list">
              {annotations.map((annotation) => {
                const label = formatTemplate(ui.annotationTooltip, {
                  date: annotation.bucket_start,
                  note: annotation.note,
                });
                return (
                  <li
                    key={annotation.id}
                    className="hmv-annotation-item"
                    data-testid="annotation-item"
                    title={label}
                  >
                    <span className="hmv-mono hmv-annotation-item__date">{annotation.bucket_start}</span>
                    <Tooltip content={label} align="start" focusable={false}>
                      <span className="hmv-annotation-item__note" data-testid="annotation-tooltip">
                        {annotation.note}
                      </span>
                    </Tooltip>
                    <Button
                      variant="ghost"
                      size="sm"
                      testId="annotation-delete"
                      icon={<Trash2 size={14} strokeWidth={2} />}
                      onClick={() => void onDeleteAnnotation(annotation.id)}
                    >
                      {ui.annotationDelete}
                    </Button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {result.narration ? (
          <section className="hmv-narration" data-testid="narration-panel" aria-label={ui.narrationHeading}>
            <h2 className="hmv-section-title">{ui.narrationHeading}</h2>
            <p>{result.narration}</p>
          </section>
        ) : null}

        {import.meta.env.VITE_PILOT_FEEDBACK === 'true' && (
          <div className="hmv-pilot-feedback" data-testid="feedback-aha" />
        )}

        <div className="hmv-result-actions">
          <Button
            variant="secondary"
            testId="export-csv-button"
            icon={<Download size={16} strokeWidth={2} />}
            onClick={handleExport}
          >
            {ui.exportCsv}
          </Button>
          <Button
            variant="ghost"
            testId="copy-url-button"
            icon={<Copy size={16} strokeWidth={2} />}
            onClick={onCopyUrl}
          >
            {ui.copyUrl}
          </Button>
          <Button
            variant="secondary"
            testId="new-analysis-button"
            icon={<RefreshCw size={16} strokeWidth={2} />}
            onClick={onNewAnalysis}
          >
            {ui.newAnalysis}
          </Button>
        </div>
      </div>
    </section>
  );
}
