import { Check, Lock } from 'lucide-react';
import { useUi } from '../../hooks/useLanguage';
import type { WizardStep } from '../../lib/types';

interface StepperProps {
  activeStep: WizardStep;
  unlockedThrough: WizardStep;
  onNavigate: (step: WizardStep) => void;
}

type NodeState = 'locked' | 'active' | 'done' | 'unlocked';

function getNodeState(step: WizardStep, activeStep: WizardStep, unlockedThrough: WizardStep): NodeState {
  if (step > unlockedThrough) return 'locked';
  if (step === activeStep) return 'active';
  if (step < activeStep) return 'done';
  return 'unlocked';
}

export function Stepper({ activeStep, unlockedThrough, onNavigate }: StepperProps) {
  const ui = useUi();
  const steps: Array<{ step: WizardStep; label: string }> = [
    { step: 1, label: ui.stepInput },
    { step: 2, label: ui.stepAnalyze },
    { step: 3, label: ui.stepVisual },
  ];
  return (
    <nav className="hmv-stepper" data-testid="stepper" aria-label={ui.appName}>
      <ol className="hmv-stepper__list">
        {steps.map(({ step, label }, index) => {
          const state = getNodeState(step, activeStep, unlockedThrough);
          const statusText =
            state === 'locked'
              ? ui.stepLocked
              : state === 'done'
                ? ui.stepCompleted
                : '';
          const ariaLabel = statusText ? `${step} ${label}, ${statusText}` : `${step} ${label}`;
          const circle = (
            <span className="hmv-stepper__circle" aria-hidden="true">
              {state === 'done' ? (
                <Check className="hmv-icon" size={14} strokeWidth={2.5} />
              ) : (
                step
              )}
            </span>
          );

          return (
            <li key={step} className={`hmv-stepper__item hmv-stepper__item--${state}`}>
              {state === 'locked' ? (
                <span
                  className="hmv-stepper__node"
                  data-testid={`step-${step}`}
                  aria-disabled="true"
                  aria-label={ariaLabel}
                >
                  <Lock className="hmv-icon" size={14} strokeWidth={2} aria-hidden="true" />
                  <span className="hmv-stepper__label">{label}</span>
                </span>
              ) : state === 'active' ? (
                <span
                  className="hmv-stepper__node"
                  data-testid={`step-${step}`}
                  aria-current="step"
                  aria-label={ariaLabel}
                >
                  {circle}
                  <span className="hmv-stepper__label">{label}</span>
                </span>
              ) : (
                <button
                  type="button"
                  className="hmv-stepper__node"
                  data-testid={`step-${step}`}
                  aria-label={ariaLabel}
                  onClick={() => onNavigate(step)}
                >
                  {circle}
                  <span className="hmv-stepper__label">{label}</span>
                </button>
              )}
              {index < steps.length - 1 && (
                <div className="hmv-stepper__connector" aria-hidden="true" />
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
