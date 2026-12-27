import { AlertCircle, Check, Loader2 } from 'lucide-react';
import type { ChecklistState } from '../../hooks/useAnalyze';
import { UI } from '../../lib/glossary';

interface ProgressChecklistProps {
  state: ChecklistState;
}

const ITEMS: Array<{ key: keyof ChecklistState; label: string }> = [
  { key: 'validation', label: UI.checklistValidation },
  { key: 'rollup', label: UI.checklistRollup },
  { key: 'baseline', label: UI.checklistBaseline },
];

export function ProgressChecklist({ state }: ProgressChecklistProps) {
  return (
    <ul className="hmv-checklist" data-testid="progress-checklist">
      {ITEMS.map(({ key, label }, index) => {
        const status = state[key];
        return (
          <li
            key={key}
            data-testid={`checklist-item-${index + 1}`}
            className={`hmv-checklist__item is-${status}`}
          >
            <span className="hmv-checklist__icon" aria-hidden="true">
              {status === 'done' && <Check className="hmv-icon" size={16} strokeWidth={2.5} />}
              {status === 'active' && (
                <Loader2 className="hmv-icon hmv-spin" size={16} strokeWidth={2} />
              )}
              {status === 'failed' && <AlertCircle className="hmv-icon" size={16} strokeWidth={2} />}
              {status === 'pending' && <span className="hmv-checklist__dot" />}
            </span>
            <span>{label}</span>
            <span className="hmv-sr-only">{status}</span>
          </li>
        );
      })}
    </ul>
  );
}
