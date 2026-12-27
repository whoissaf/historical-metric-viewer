import type { ReactNode } from 'react';
import { Footer } from '../components/layout/Footer';
import { Header } from '../components/layout/Header';
import { Stepper } from '../components/ui/Stepper';
import { Toast } from '../components/ui/Toast';
import type { FreshnessLevel, WizardStep } from '../lib/types';

interface LayoutProps {
  children: ReactNode;
  freshnessLevel: FreshnessLevel;
  freshnessDays: number | null;
  lastBucket: string | null;
  activeStep: WizardStep;
  unlockedThrough: WizardStep;
  onNavigateStep: (step: WizardStep) => void;
  toastMessage: string | null;
}

export function Layout({
  children,
  freshnessLevel,
  freshnessDays,
  lastBucket,
  activeStep,
  unlockedThrough,
  onNavigateStep,
  toastMessage,
}: LayoutProps) {
  return (
    <div className="hmv-app">
      <Header
        freshnessLevel={freshnessLevel}
        freshnessDays={freshnessDays}
        lastBucket={lastBucket}
      />
      <div className="hmv-container hmv-stepper-bar">
        <Stepper
          activeStep={activeStep}
          unlockedThrough={unlockedThrough}
          onNavigate={onNavigateStep}
        />
      </div>
      <main className="hmv-container hmv-main" id="main-content">
        {children}
      </main>
      <Footer />
      <Toast message={toastMessage} />
    </div>
  );
}
