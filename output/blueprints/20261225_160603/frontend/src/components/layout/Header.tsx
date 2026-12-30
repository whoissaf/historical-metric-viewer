import { Database } from 'lucide-react';
import { useUi } from '../../hooks/useLanguage';
import type { FreshnessLevel } from '../../lib/types';
import { Badge } from '../ui/Badge';
import { Tooltip } from '../ui/Tooltip';
import { FreshnessBadge } from './FreshnessBadge';
import { LanguageToggle } from './LanguageToggle';
import { ThemeToggle } from './ThemeToggle';

interface HeaderProps {
  freshnessLevel: FreshnessLevel;
  freshnessDays: number | null;
  lastBucket: string | null;
}

export function Header({ freshnessLevel, freshnessDays, lastBucket }: HeaderProps) {
  const ui = useUi();

  return (
    <header className="hmv-header" data-testid="app-header">
      <div className="hmv-container hmv-header__inner">
        <div className="hmv-header__brand">
          <span className="hmv-header__logo" aria-hidden="true">
            <Database size={20} strokeWidth={2} />
          </span>
          <span className="hmv-header__title">{ui.appName}</span>
        </div>
        <div className="hmv-header__badges">
          <LanguageToggle />
          <ThemeToggle />
          <Tooltip content={ui.datasetTooltip} align="end" focusable={false}>
            <Badge variant="dataset" testId="dataset-badge">
              {ui.datasetBadge}
            </Badge>
          </Tooltip>
          <FreshnessBadge
            level={freshnessLevel}
            days={freshnessDays}
            lastBucket={lastBucket}
          />
        </div>
      </div>
    </header>
  );
}
