import { UI } from '../../lib/glossary';

export function ProgressBar() {
  return (
    <div
      className="hmv-progress"
      role="progressbar"
      aria-label={UI.stepAnalyze}
      aria-valuetext={UI.analyzeTitle}
    >
      <div className="hmv-progress__indicator" />
    </div>
  );
}
