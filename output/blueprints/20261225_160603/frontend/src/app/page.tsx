import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { Layout } from './layout';
import { StepAnalyze } from '../components/wizard/StepAnalyze';
import { StepInput } from '../components/wizard/StepInput';
import { useAnalyze } from '../hooks/useAnalyze';
import { useAnnotations } from '../hooks/useAnnotations';
import { useCompare } from '../hooks/useCompare';
import { useFreshness } from '../hooks/useFreshness';
import { useUi } from '../hooks/useLanguage';
import { useMetrics } from '../hooks/useMetrics';
import { useToast } from '../hooks/useToast';
import { useUrlState, type SharedOptions } from '../hooks/useUrlState';
import { inclusiveDays } from '../lib/date';
import { GLOSSARY } from '../lib/glossary';
import type { InputSelection, WizardStep } from '../lib/types';

const StepVisual = lazy(() =>
  import('../components/wizard/StepVisual').then((module) => ({ default: module.StepVisual }))
);

const EMPTY_SELECTION: InputSelection = {
  metricName: '',
  startDate: '',
  endDate: '',
  granularity: 'day',
};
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
      granularity: parsed.granularity === 'week' ? 'week' : 'day',
      anomalyConfig: parsed.anomalyConfig,
    };
  } catch {
    return EMPTY_SELECTION;
  }
}

export function Page() {
  const ui = useUi();
  const { shared, writeSharedState, clearSharedState } = useUrlState();
  const metricsHook = useMetrics();
  const freshnessHook = useFreshness();
  const analyzeHook = useAnalyze();
  const compareHook = useCompare();
  const toast = useToast();

  const [selection, setSelection] = useState<InputSelection>(() =>
    shared.selection
      ? {
          ...shared.selection,
          granularity: shared.options.granularity,
          anomalyConfig: shared.options.anomalyConfig,
        }
      : loadDraft()
  );
  const [step, setStep] = useState<WizardStep>(1);
  const [direction, setDirection] = useState<'forward' | 'back'>('forward');
  const [showPrevious, setShowPrevious] = useState(shared.options.compare);
  const restored = useRef(false);

  const result = analyzeHook.result;
  const annotationsHook = useAnnotations(
    result?.metric_name ?? '',
    result?.time_range.start ?? '',
    result?.time_range.end ?? ''
  );

  const selectedMetric = metricsHook.metrics.find((m) => m.metric_name === selection.metricName);
  const unit = selectedMetric?.unit ?? (result ? GLOSSARY.metricUnits[result.metric_name] ?? '' : '');

  const days = inclusiveDays(selection.startDate, selection.endDate);

  const rangeError = (() => {
    if (!selection.startDate || !selection.endDate) return null;
    if (days === null || days < 1) return ui.rangeOrderError;
    if (days < GLOSSARY.ranges.minDays) return ui.rangeMinError;
    if (days > GLOSSARY.ranges.maxDays) return ui.rangeMaxError;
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
    result && step === 3
      ? 3
      : inputValid || step >= 2
        ? 2
        : 1;

  const currentOptions = useCallback(
    (compare = false): SharedOptions => ({
      granularity: selection.granularity ?? 'day',
      anomalyConfig: selection.anomalyConfig,
      compare,
    }),
    [selection.granularity, selection.anomalyConfig]
  );

  const runAnalysis = useCallback(
    async (target: InputSelection, queryLogId?: number, options?: SharedOptions) => {
      try {
        window.sessionStorage.setItem(DRAFT_KEY, JSON.stringify(target));
      } catch {
        // Draft opsional: analisis tetap jalan tanpa sessionStorage.
      }
      setDirection('forward');
      setStep(2);
      compareHook.reset();
      setShowPrevious(options?.compare ?? false);
      const response = await analyzeHook.execute(target, queryLogId);
      if (response) {
        freshnessHook.applyResultFreshness(
          response.freshness.days,
          response.freshness.max_bucket
        );
        writeSharedState(target, response.query_log_id, options);
        // Auto-transition <200ms (PRD 3.3), cukup untuk membaca checklist selesai.
        await new Promise((resolve) => window.setTimeout(resolve, 140));
        setStep(3);
        if (options?.compare) {
          await compareHook.execute(target);
          setShowPrevious(true);
        }
      }
    },
    [analyzeHook, compareHook, freshnessHook, writeSharedState]
  );

  useEffect(() => {
    if (restored.current) return;
    restored.current = true;
    if (shared.shouldAutoRun && shared.selection) {
      const target: InputSelection = {
        ...shared.selection,
        granularity: shared.options.granularity,
        anomalyConfig: shared.options.anomalyConfig,
      };
      setSelection(target);
      void runAnalysis(target, shared.queryLogId ?? undefined, shared.options);
    }
  }, [runAnalysis, shared]);

  const handleAnalyze = useCallback(() => {
    if (!inputValid) return;
    void runAnalysis(selection, undefined, currentOptions(false));
  }, [inputValid, runAnalysis, selection, currentOptions]);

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

  const handleCompare = useCallback(async () => {
    if (!result) return;
    const response = await compareHook.execute(selection);
    if (response) {
      setShowPrevious(true);
      writeSharedState(selection, result.query_log_id, currentOptions(true));
    }
  }, [compareHook, currentOptions, result, selection, writeSharedState]);

  const handleAddAnnotation = useCallback(async (date: string, note: string) => {
    await annotationsHook.add(date, note);
    toast.show(ui.annotationSaved);
  }, [annotationsHook, toast, ui.annotationSaved]);

  const handleDeleteAnnotation = useCallback(async (id: number) => {
    await annotationsHook.remove(id);
    toast.show(ui.annotationDeleted);
  }, [annotationsHook, toast, ui.annotationDeleted]);

  const handleCopyUrl = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      toast.show(ui.toastUrlCopied);
    } catch {
      // Tanpa toast error: clipboard gagal tidak mengubah state analisis.
    }
  }, [toast, ui.toastUrlCopied]);

  const handleNewAnalysis = useCallback(() => {
    analyzeHook.reset();
    compareHook.reset();
    setShowPrevious(false);
    clearSharedState();
    try {
      window.sessionStorage.removeItem(DRAFT_KEY);
    } catch {
      // Draft opsional.
    }
    setSelection(EMPTY_SELECTION);
    setDirection('back');
    setStep(1);
    toast.show(ui.toastReset);
  }, [analyzeHook, compareHook, clearSharedState, toast, ui.toastReset]);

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
        {step === 3 && result && (
          <Suspense fallback={<div className="hmv-card">{ui.analyzeTitle}</div>}>
            <StepVisual
              result={result}
              unit={unit}
              compareResult={compareHook.result}
              compareLoading={compareHook.loading}
              showPrevious={showPrevious}
              onToggleShowPrevious={() => setShowPrevious((prev) => !prev)}
              onCompare={() => void handleCompare()}
              annotations={annotationsHook.items}
              onAddAnnotation={handleAddAnnotation}
              onDeleteAnnotation={handleDeleteAnnotation}
              onCopyUrl={() => void handleCopyUrl()}
              onNewAnalysis={handleNewAnalysis}
            />
          </Suspense>
        )}
      </div>
    </Layout>
  );
}
