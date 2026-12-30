import { RefreshCw } from 'lucide-react';
import { Button } from '../ui/Button';
import { ProgressBar } from '../ui/ProgressBar';
import { ProgressChecklist } from '../ui/ProgressChecklist';
import { Alert } from '../ui/Alert';
import { useUi } from '../../hooks/useLanguage';
import type { ChecklistState } from '../../hooks/useAnalyze';
import type { AnalyzeError } from '../../lib/types';

interface StepAnalyzeProps {
  checklist: ChecklistState;
  error: AnalyzeError | null;
  onRetry: () => void;
  onBack: () => void;
}

export function StepAnalyze({ checklist, error, onRetry, onBack }: StepAnalyzeProps) {
  const ui = useUi();
  return (
    <section className="hmv-step" data-testid="step-2-content" aria-labelledby="step-analyze-title">
      <div className="hmv-card hmv-analyze-card">
        <h1 className="hmv-display" id="step-analyze-title">
          {error ? ui.stepAnalyze : ui.analyzeTitle}
        </h1>
        <ProgressChecklist state={checklist} />
        {error ? (
          <Alert
            variant="error"
            testId="step-2-error"
            description={error.message}
            action={
              <div className="hmv-inline-actions">
                <Button
                  variant="primary"
                  testId="step-2-retry"
                  icon={<RefreshCw size={16} strokeWidth={2} />}
                  onClick={onRetry}
                >
                  {ui.retry}
                </Button>
                <Button variant="secondary" testId="step-2-back" onClick={onBack}>
                  {ui.backToInput}
                </Button>
              </div>
            }
          />
        ) : (
          <ProgressBar />
        )}
      </div>
    </section>
  );
}
