import { Activity } from 'lucide-react';
import { Badge } from '../ui/Badge';
import { Tooltip } from '../ui/Tooltip';
import { formatTemplate, UI } from '../../lib/glossary';
import type { FreshnessLevel } from '../../lib/types';

interface FreshnessBadgeProps {
  level: FreshnessLevel;
  days: number | null;
  lastBucket: string | null;
}

function labelFor(level: FreshnessLevel, days: number | null): string {
  if (days === null) return UI.freshnessUnavailable;
  switch (level) {
    case 'ok':
      return days === 0 ? UI.freshnessToday : formatTemplate(UI.freshnessOk, { n: days });
    case 'warn':
      return formatTemplate(UI.freshnessWarn, { n: days });
    case 'block':
      return formatTemplate(UI.freshnessBlock, { n: days });
    case 'unavailable':
      return UI.freshnessUnavailable;
  }
}

function tooltipFor(level: FreshnessLevel, lastBucket: string | null): string {
  if (level === 'unavailable' || !lastBucket) return UI.freshnessTooltipUnavailable;
  const template =
    level === 'ok'
      ? UI.freshnessTooltipOk
      : level === 'warn'
        ? UI.freshnessTooltipWarn
        : UI.freshnessTooltipBlock;
  return formatTemplate(template, { date: lastBucket });
}

export function FreshnessBadge({ level, days, lastBucket }: FreshnessBadgeProps) {
  return (
    <Tooltip content={tooltipFor(level, lastBucket)} align="end" focusable={false}>
      <Badge
        variant={`freshness-${level}`}
        state={level}
        testId="freshness-badge"
        icon={<Activity size={14} strokeWidth={2} />}
      >
        {labelFor(level, days)}
      </Badge>
    </Tooltip>
  );
}
