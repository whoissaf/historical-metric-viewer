import { useId, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart as RechartsLineChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { formatDayLong, formatDayShort, formatNumber } from '../../lib/date';
import { formatTemplate, UI } from '../../lib/glossary';
import type { Anomaly, Baseline, Bucket } from '../../lib/types';

interface ChartRow extends Bucket {
  anomalyRule: string | null;
}

interface LineChartProps {
  metricName: string;
  buckets: Bucket[];
  baseline: Baseline;
  anomalies: Anomaly[];
  unit: string;
}

interface TooltipPayloadItem {
  payload?: ChartRow;
}

function TooltipContent({
  active,
  payload,
  baseline,
  unit,
}: {
  active?: boolean;
  payload?: TooltipPayloadItem[];
  baseline: Baseline;
  unit: string;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  return <ChartDetails row={row} baseline={baseline} unit={unit} floating />;
}

function ChartDetails({
  row,
  baseline,
  unit,
  floating = false,
}: {
  row: ChartRow;
  baseline: Baseline;
  unit: string;
  floating?: boolean;
}) {
  return (
    <div className={`hmv-chart-details ${floating ? 'hmv-chart-details--floating' : ''}`} role="tooltip">
      <p className="hmv-chart-details__date hmv-mono">{formatDayLong(row.bucket_start)}</p>
      {row.is_gap || row.avg_value === null ? (
        <p className="hmv-chart-details__empty">{UI.chartNoData}</p>
      ) : (
        <dl className="hmv-chart-details__list">
          <div>
            <dt>{UI.chartTooltipValue}</dt>
            <dd className="hmv-mono">{formatNumber(row.avg_value, unit)}</dd>
          </div>
          <div>
            <dt>{UI.chartTooltipBaselineMedian}</dt>
            <dd className="hmv-mono">{formatNumber(baseline.median, unit)}</dd>
          </div>
          <div>
            <dt>{UI.chartTooltipBaselineP95}</dt>
            <dd className="hmv-mono">{formatNumber(baseline.p95, unit)}</dd>
          </div>
          {row.anomalyRule && (
            <div>
              <dt>{UI.chartTooltipRule}</dt>
              <dd className="hmv-mono hmv-chart-details__rule">{row.anomalyRule}</dd>
            </div>
          )}
          {row.sample_count > 0 && (
            <div>
              <dt>{UI.chartTooltipSample}</dt>
              <dd className="hmv-mono">{row.sample_count}</dd>
            </div>
          )}
        </dl>
      )}
    </div>
  );
}

export function LineChart({ metricName, buckets, baseline, anomalies, unit }: LineChartProps) {
  const [focusedRow, setFocusedRow] = useState<ChartRow | null>(null);
  const focusTooltipId = useId();
  const anomalyByDate = new Map(anomalies.map((anomaly) => [anomaly.bucket_start, anomaly]));
  const rows: ChartRow[] = buckets.map((bucket) => ({
    ...bucket,
    anomalyRule: anomalyByDate.get(bucket.bucket_start)?.rule ?? null,
  }));

  const summary = formatTemplate(UI.chartSummary, {
    metric: metricName,
    start: buckets[0]?.bucket_start ?? '',
    end: buckets[buckets.length - 1]?.bucket_start ?? '',
    median: formatNumber(baseline.median, unit),
    p95: formatNumber(baseline.p95, unit),
    n: anomalies.length,
  });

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

  const gapCount = buckets.filter((bucket) => bucket.is_gap).length;

  return (
    <div className="hmv-chart" data-testid="chart" data-gap-count={gapCount} role="img" aria-label={summary}>
      <div className="hmv-chart__canvas">
        <ResponsiveContainer width="100%" height="100%">
          <RechartsLineChart data={rows} margin={{ top: 12, right: 12, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="bucket_start"
              tickFormatter={formatDayShort}
              minTickGap={24}
              tick={{ fill: 'var(--color-text-muted)', fontSize: 12, fontFamily: 'var(--font-sans)' }}
              tickLine={false}
              axisLine={{ stroke: 'var(--color-border-strong)' }}
            />
            <YAxis
              tickFormatter={(value: number) => formatNumber(value, unit)}
              width={unit === '%' ? 52 : 68}
              tick={{ fill: 'var(--color-text-muted)', fontSize: 12, fontFamily: 'var(--font-sans)' }}
              tickLine={false}
              axisLine={false}
              domain={['auto', 'auto']}
            />
            <RechartsTooltip
              content={(tooltipProps) => (
                <TooltipContent {...tooltipProps} baseline={baseline} unit={unit} />
              )}
              cursor={{ stroke: 'var(--color-border-strong)', strokeWidth: 1, strokeDasharray: '3 3' }}
              isAnimationActive={false}
            />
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
          </RechartsLineChart>
        </ResponsiveContainer>
      </div>
      <p className="hmv-chart__caption">{UI.chartFocusHelp}</p>
      <div id={focusTooltipId} className="hmv-chart__focus-region" aria-live="polite">
        {focusedRow && <ChartDetails row={focusedRow} baseline={baseline} unit={unit} />}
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
              <td>{row.is_gap || row.avg_value === null ? UI.chartNoData : formatNumber(row.avg_value, unit)}</td>
              <td>{formatNumber(baseline.median, unit)}</td>
              <td>{formatNumber(baseline.p95, unit)}</td>
              <td>{row.anomalyRule ?? ''}</td>
              <td>{row.sample_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
