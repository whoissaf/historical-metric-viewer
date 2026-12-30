import { Activity } from 'lucide-react';
import { Badge } from '../ui/Badge';
import { Tooltip } from '../ui/Tooltip';
import { useUi } from '../../hooks/useLanguage';
import { formatTemplate, type UiStrings } from '../../lib/glossary';
import type { FreshnessLevel } from '../../lib/types';

interface FreshnessBadgeProps {
  level: FreshnessLevel;
  days: number | null;
  lastBucket: string | null;
}

function labelFor(level: FreshnessLevel, days: number | null, ui: UiStrings): string {
  if (days === null) return ui.freshnessUnavailable;
  switch (level) {
    case 'ok':
      return days === 0 ? ui.freshnessToday : formatTemplate(ui.freshnessOk, { n: days });
    case 'warn':
      return formatTemplate(ui.freshnessWarn, { n: days });
    case 'block':
      return formatTemplate(ui.freshnessBlock, { n: days });
    case 'unavailable':
      return ui.freshnessUnavailable;
  }
}

function tooltipFor(level: FreshnessLevel, lastBucket: string | null, ui: UiStrings): string {
  if (level === 'unavailable' || !lastBucket) return ui.freshnessTooltipUnavailable;
  const template =
    level === 'ok'
      ? ui.freshnessTooltipOk
      : level === 'warn'
        ? ui.freshnessTooltipWarn
        : ui.freshnessTooltipBlock;
  return formatTemplate(template, { date: lastBucket });
}

export function FreshnessBadge({ level, days, lastBucket }: FreshnessBadgeProps) {
  const ui = useUi();
  return (
    <Tooltip content={tooltipFor(level, lastBucket, ui)} align="end" focusable={false}>
      <Badge
        variant={`freshness-${level}`}
        state={level}
        testId="freshness-badge"
        icon={<Activity size={14} strokeWidth={2} />}
      >
        {labelFor(level, days, ui)}
      </Badge>
    </Tooltip>
  );
}
