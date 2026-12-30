import { useId, useMemo, useState } from 'react';
import {
  Brush,
  CartesianGrid,
  Line,
  LineChart as RechartsLineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useLanguage, useUi } from '../../hooks/useLanguage';
import { formatDayLong, formatDayShort, formatNumber } from '../../lib/date';
import { formatTemplate, type UiStrings } from '../../lib/glossary';
import type { Anomaly, Annotation, Baseline, Bucket } from '../../lib/types';
import { Button } from '../ui/Button';

interface ChartRow extends Bucket {
  anomalyRule: string | null;
  previous_value: number | null;
  annotationNote: string | null;
}

interface LineChartProps {
  metricName: string;
  buckets: Bucket[];
  baseline: Baseline;
  anomalies: Anomaly[];
  unit: string;
  previousBuckets?: Bucket[] | null;
  showPrevious?: boolean;
  annotations?: Annotation[];
}

interface TooltipPayloadItem {
  payload?: ChartRow;
}

function ChartDetails({
  row,
  baseline,
  unit,
  ui,
  language,
  floating = false,
}: {
  row: ChartRow;
  baseline: Baseline;
  unit: string;
  ui: UiStrings;
  language: 'id' | 'en';
  floating?: boolean;
}) {
  return (
    <div className={`hmv-chart-details ${floating ? 'hmv-chart-details--floating' : ''}`} role="tooltip">
      <p className="hmv-chart-details__date hmv-mono">{formatDayLong(row.bucket_start, language)}</p>
      {row.is_gap || row.avg_value === null ? (
        <p className="hmv-chart-details__empty">{ui.chartNoData}</p>
      ) : (
        <dl className="hmv-chart-details__list">
          <div>
            <dt>{ui.chartTooltipValue}</dt>
            <dd className="hmv-mono">{formatNumber(row.avg_value, unit, language)}</dd>
          </div>
          {row.previous_value !== null && (
            <div>
              <dt>{ui.comparePreviousLabel}</dt>
              <dd className="hmv-mono">{formatNumber(row.previous_value, unit, language)}</dd>
            </div>
          )}
          <div>
            <dt>{ui.chartTooltipBaselineMedian}</dt>
            <dd className="hmv-mono">{formatNumber(baseline.median, unit, language)}</dd>
          </div>
          <div>
            <dt>{ui.chartTooltipBaselineP95}</dt>
            <dd className="hmv-mono">{formatNumber(baseline.p95, unit, language)}</dd>
          </div>
          {row.anomalyRule && (
            <div>
              <dt>{ui.chartTooltipRule}</dt>
              <dd className="hmv-mono hmv-chart-details__rule">{row.anomalyRule}</dd>
            </div>
          )}
          {row.sample_count > 0 && (
            <div>
              <dt>{ui.chartTooltipSample}</dt>
              <dd className="hmv-mono">{row.sample_count}</dd>
            </div>
          )}
          {row.annotationNote && (
            <div>
              <dt>{ui.annotationHeading}</dt>
              <dd>{row.annotationNote}</dd>
            </div>
          )}
        </dl>
      )}
    </div>
  );
}

export function LineChart({
  metricName,
  buckets,
  baseline,
  anomalies,
  unit,
  previousBuckets,
  showPrevious = false,
  annotations = [],
}: LineChartProps) {
  const [focusedRow, setFocusedRow] = useState<ChartRow | null>(null);
  const [brushRange, setBrushRange] = useState<{ startIndex: number; endIndex: number } | null>(null);
  const focusTooltipId = useId();
  const ui = useUi();
  const { language } = useLanguage();

  const anomalyByDate = useMemo(
    () => new Map(anomalies.map((anomaly) => [anomaly.bucket_start, anomaly])),
    [anomalies]
  );
  const previousByDate = useMemo(
    () => new Map((previousBuckets ?? []).map((bucket) => [bucket.bucket_start, bucket.avg_value])),
    [previousBuckets]
  );
  const annotationByDate = useMemo(
    () => new Map(annotations.map((annotation) => [annotation.bucket_start, annotation])),
    [annotations]
  );

  const rows: ChartRow[] = buckets.map((bucket) => ({
    ...bucket,
    anomalyRule: anomalyByDate.get(bucket.bucket_start)?.rule ?? null,
    previous_value: showPrevious ? (previousByDate.get(bucket.bucket_start) ?? null) : null,
    annotationNote: annotationByDate.get(bucket.bucket_start)?.note ?? null,
  }));

  const summary = formatTemplate(ui.chartSummary, {
    metric: metricName,
    start: buckets[0]?.bucket_start ?? '',
    end: buckets[buckets.length - 1]?.bucket_start ?? '',
    median: formatNumber(baseline.median, unit, language),
    p95: formatNumber(baseline.p95, unit, language),
    n: anomalies.length,
  });

  const gapCount = buckets.filter((bucket) => bucket.is_gap).length;
  const isZoomed = brushRange !== null && (brushRange.startIndex > 0 || brushRange.endIndex < rows.length - 1);
  const startIndex = brushRange?.startIndex ?? 0;
  const endIndex = brushRange?.endIndex ?? Math.max(0, rows.length - 1);

  const renderDot = (props: { cx?: number; cy?: number; index?: number; payload?: ChartRow }) => {
    const { cx, cy, index, payload } = props;
    if (cx === undefined || cy === undefined || !payload || !payload.anomalyRule) {
      return <g key={`dot-${index ?? 0}`} />;
    }
    return (
      <circle
        key={`anomaly-${payload.bucket_start}-${index ?? 0}`}
        data-testid="anomaly-marker"
        cx={cx}
        cy={cy}
        r={4}
        className="hmv-chart__anomaly-dot"
        aria-hidden="true"
        onFocus={() => setFocusedRow(payload)}
        onBlur={() => setFocusedRow(null)}
      />
    );
  };

  return (
    <div
      className="hmv-chart"
      data-testid="chart"
      data-gap-count={gapCount}
      data-zoom-start={startIndex}
      data-zoom-end={endIndex}
      role="group"
      aria-label={summary}
    >
      <div className="hmv-chart__canvas">
        <ResponsiveContainer width="100%" height="100%">
          <RechartsLineChart data={rows} margin={{ top: 12, right: 12, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="bucket_start"
              tickFormatter={(value: string) => formatDayShort(value, language)}
              minTickGap={24}
              tick={{ fill: 'var(--color-text-muted)', fontSize: 12, fontFamily: 'var(--font-sans)' }}
              tickLine={false}
              axisLine={{ stroke: 'var(--color-border-strong)' }}
            />
            <YAxis
              tickFormatter={(value: number) => formatNumber(value, unit, language)}
              width={unit === '%' ? 52 : 68}
              tick={{ fill: 'var(--color-text-muted)', fontSize: 12, fontFamily: 'var(--font-sans)' }}
              tickLine={false}
              axisLine={false}
              domain={['auto', 'auto']}
            />
            <RechartsTooltip
              content={(tooltipProps) => {
                const item = (tooltipProps as { payload?: TooltipPayloadItem[] }).payload?.[0];
                return (
                  <ChartDetails
                    row={item?.payload ?? rows[0]}
                    baseline={baseline}
                    unit={unit}
                    ui={ui}
                    language={language}
                    floating
                  />
                );
              }}
              cursor={{ stroke: 'var(--color-border-strong)', strokeWidth: 1, strokeDasharray: '3 3' }}
              isAnimationActive={false}
            />
            {showPrevious && (
              <Line
                type="monotone"
                dataKey="previous_value"
                stroke="var(--color-previous-line)"
                strokeWidth={2}
                strokeDasharray="5 4"
                connectNulls={false}
                isAnimationActive={false}
                dot={false}
                activeDot={false}
              />
            )}
            <Line
              type="monotone"
              dataKey="avg_value"
              stroke="var(--color-primary)"
              strokeWidth={2}
              connectNulls={false}
              isAnimationActive={false}
              dot={renderDot}
              activeDot={{ r: 5, fill: 'var(--color-primary)', stroke: 'var(--color-surface)', strokeWidth: 2 }}
            />
            {annotations.map((annotation) => {
              const label = formatTemplate(ui.annotationTooltip, {
                date: annotation.bucket_start,
                note: annotation.note,
              });
              return (
                <ReferenceLine
                  key={annotation.id}
                  x={annotation.bucket_start}
                  stroke="var(--color-warning)"
                  strokeWidth={1.5}
                  strokeDasharray="4 3"
                  shape={(props: unknown) => {
                    const p = props as { x?: number; y?: number; height?: number };
                    const x = p.x ?? 0;
                    const y = p.y ?? 0;
                    const height = p.height ?? 0;
                    return (
                      <g data-testid="annotation-marker" aria-hidden="true">
                        <title>{label}</title>
                        <line x1={x} y1={y} x2={x} y2={y + height} stroke="var(--color-warning)" strokeWidth={1.5} strokeDasharray="4 3" />
                        <circle cx={x} cy={y} r={4} fill="var(--color-warning)" stroke="var(--color-surface)" strokeWidth={1} />
                      </g>
                    );
                  }}
                />
              );
            })}
            <Brush
              dataKey="bucket_start"
              height={28}
              stroke="var(--color-border-strong)"
              fill="var(--color-surface-alt)"
              travellerWidth={8}
              startIndex={startIndex}
              endIndex={endIndex}
              aria-label={ui.chartBrushLabel}
              onChange={(range) => {
                if (range.startIndex !== undefined && range.endIndex !== undefined) {
                  setBrushRange({ startIndex: range.startIndex, endIndex: range.endIndex });
                }
              }}
            />
          </RechartsLineChart>
        </ResponsiveContainer>
      </div>
      {isZoomed && (
        <div className="hmv-chart__zoom-actions">
          <Button
            variant="secondary"
            size="sm"
            testId="reset-zoom-button"
            onClick={() => setBrushRange(null)}
          >
            {ui.resetZoom}
          </Button>
        </div>
      )}
      <p className="hmv-chart__caption">{ui.chartFocusHelp}</p>
      <div id={focusTooltipId} className="hmv-chart__focus-region" aria-live="polite">
        {focusedRow && (
          <ChartDetails row={focusedRow} baseline={baseline} unit={unit} ui={ui} language={language} />
        )}
      </div>
      <table className="sr-only hmv-sr-table">
        <caption>{summary}</caption>
        <thead>
          <tr>
            <th scope="col">bucket_start</th>
            <th scope="col">avg_value</th>
            <th scope="col">baseline_median</th>
            <th scope="col">baseline_p95</th>
            <th scope="col">rule</th>
            <th scope="col">sample_count</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.bucket_start}>
              <td>{row.bucket_start}</td>
              <td>{row.is_gap || row.avg_value === null ? ui.chartNoData : formatNumber(row.avg_value, unit, language)}</td>
              <td>{formatNumber(baseline.median, unit, language)}</td>
              <td>{formatNumber(baseline.p95, unit, language)}</td>
              <td>{row.anomalyRule ?? ''}</td>
              <td>{row.sample_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
