import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { Layout } from './layout';
import { StepAnalyze } from '../components/wizard/StepAnalyze';
import { StepInput } from '../components/wizard/StepInput';
import { useAnalyze } from '../hooks/useAnalyze';
import { useFreshness } from '../hooks/useFreshness';
import { useMetrics } from '../hooks/useMetrics';
import { useToast } from '../hooks/useToast';
import { useUrlState } from '../hooks/useUrlState';
import { inclusiveDays } from '../lib/date';
import { GLOSSARY, UI } from '../lib/glossary';
import type { InputSelection, WizardStep } from '../lib/types';

const StepVisual = lazy(() =>
  import('../components/wizard/StepVisual').then((module) => ({ default: module.StepVisual }))
);

const EMPTY_SELECTION: InputSelection = { metricName: '', startDate: '', endDate: '' };
const DRAFT_KEY = 'hmv:draft-selection';

function loadDraft(): InputSelection {
  try {
    const raw = window.sessionStorage.getItem(DRAFT_KEY);
    if (!raw) return EMPTY_SELECTION;
    const parsed = JSON.parse(raw) as Partial<InputSelection>;
    return {
      metricName: parsed.metricName ?? '',
      startDate: parsed.startDate ?? '',
      endDate: parsed.endDate ?? '',
    };
  } catch {
    return EMPTY_SELECTION;
  }
}

export function Page() {
  const { shared, writeSharedState, clearSharedState } = useUrlState();
  const metricsHook = useMetrics();
  const freshnessHook = useFreshness();
  const analyzeHook = useAnalyze();
  const toast = useToast();

  const [selection, setSelection] = useState<InputSelection>(
    () => shared.selection ?? loadDraft()
  );
  const [step, setStep] = useState<WizardStep>(1);
  const [direction, setDirection] = useState<'forward' | 'back'>('forward');
  const restored = useRef(false);

  const days = inclusiveDays(selection.startDate, selection.endDate);

  const rangeError = (() => {
    if (!selection.startDate || !selection.endDate) return null;
    if (days === null || days < 1) return UI.rangeOrderError;
    if (days < GLOSSARY.ranges.minDays) return UI.rangeMinError;
    if (days > GLOSSARY.ranges.maxDays) return UI.rangeMaxError;
    return null;
  })();

  const freshnessBlocked = freshnessHook.level === 'block';
  const inputValid =
    selection.metricName !== '' &&
    rangeError === null &&
    days !== null &&
    !freshnessBlocked &&
    metricsHook.status === 'ready';

  const unlockedThrough: WizardStep =
    analyzeHook.result && step === 3
      ? 3
      : inputValid || step >= 2
        ? 2
        : 1;

  const runAnalysis = useCallback(
    async (target: InputSelection, queryLogId?: number) => {
      try {
        window.sessionStorage.setItem(DRAFT_KEY, JSON.stringify(target));
      } catch {
        // Draft opsional: analisis tetap jalan tanpa sessionStorage.
      }
      setDirection('forward');
      setStep(2);
      const response = await analyzeHook.execute(target, queryLogId);
      if (response) {
        freshnessHook.applyResultFreshness(
          response.freshness.days,
          response.freshness.max_bucket
        );
        writeSharedState(target, response.query_log_id);
        // Auto-transition <200ms (PRD 3.3), cukup untuk membaca checklist selesai.
        await new Promise((resolve) => window.setTimeout(resolve, 140));
        setStep(3);
      }
    },
    [analyzeHook, freshnessHook, writeSharedState]
  );

  useEffect(() => {
    if (restored.current) return;
    restored.current = true;
    if (shared.shouldAutoRun && shared.selection) {
      void runAnalysis(shared.selection, shared.queryLogId ?? undefined);
    }
  }, [runAnalysis, shared]);

  const handleAnalyze = useCallback(() => {
    if (!inputValid) return;
    void runAnalysis(selection);
  }, [inputValid, runAnalysis, selection]);

  const handleRetry = useCallback(() => {
    if (!selection.metricName) return;
    void runAnalysis(selection);
  }, [runAnalysis, selection]);

  const handleNavigateStep = useCallback(
    (target: WizardStep) => {
      if (target === 1) {
        setDirection('back');
        setStep(1);
        return;
      }
      if (target === 2 && unlockedThrough >= 2) {
        if (analyzeHook.result) {
          void runAnalysis(selection, analyzeHook.result.query_log_id);
        } else {
          handleAnalyze();
        }
        return;
      }
      if (target === 3 && analyzeHook.result) {
        setDirection('forward');
        setStep(3);
      }
    },
    [analyzeHook.result, handleAnalyze, runAnalysis, selection, unlockedThrough]
  );

  const handleCopyUrl = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      toast.show(UI.toastUrlCopied);
    } catch {
      // Tanpa toast error: clipboard gagal tidak mengubah state analisis.
    }
  }, [toast]);

  const handleNewAnalysis = useCallback(() => {
    analyzeHook.reset();
    clearSharedState();
    try {
      window.sessionStorage.removeItem(DRAFT_KEY);
    } catch {
      // Draft opsional.
    }
    setSelection(EMPTY_SELECTION);
    setDirection('back');
    setStep(1);
    toast.show(UI.toastReset);
  }, [analyzeHook, clearSharedState, toast]);

  return (
    <Layout
      freshnessLevel={freshnessHook.level}
      freshnessDays={freshnessHook.freshnessDays}
      lastBucket={freshnessHook.lastBucket}
      activeStep={step}
      unlockedThrough={unlockedThrough}
      onNavigateStep={handleNavigateStep}
      toastMessage={toast.message}
    >
      <div key={step} className={`hmv-step-transition ${direction === 'forward' ? 'is-forward' : ''}`}>
        {step === 1 && (
          <StepInput
            metrics={metricsHook.metrics}
            metricsStatus={metricsHook.status}
            onRetryMetrics={metricsHook.retry}
            selection={selection}
            onChange={setSelection}
            rangeError={rangeError}
            freshnessBlocked={freshnessBlocked}
            valid={inputValid}
            days={days}
            onAnalyze={handleAnalyze}
          />
        )}
        {step === 2 && (
          <StepAnalyze
            checklist={analyzeHook.checklist}
            error={analyzeHook.error}
            onRetry={handleRetry}
            onBack={() => {
              setDirection('back');
              setStep(1);
            }}
          />
        )}
        {step === 3 && analyzeHook.result && (
          <Suspense fallback={<div className="hmv-card">{UI.analyzeTitle}</div>}>
            <StepVisual
              result={analyzeHook.result}
              onCopyUrl={() => void handleCopyUrl()}
              onNewAnalysis={handleNewAnalysis}
            />
          </Suspense>
        )}
      </div>
    </Layout>
  );
}
