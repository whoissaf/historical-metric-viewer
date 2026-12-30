import { useUi } from '../../hooks/useLanguage';
import type { UiStrings } from '../../lib/glossary';

function termsFor(ui: UiStrings): Array<[string, string]> {
  return [
    [ui.glossaryTitle, ui.termMetricRollup],
    [ui.glossaryBucket, ui.termBucket],
    [ui.glossaryGranularity, ui.termGranularity],
    [ui.glossaryFreshness, ui.termFreshness],
    [ui.glossaryBaseline, ui.termBaseline],
    [ui.glossaryAnomaly, ui.termAnomaly],
    [ui.glossaryTimeRange, ui.termTimeRange],
    [ui.glossaryDataset, ui.termDataset],
  ];
}

export function Footer() {
  const ui = useUi();
  return (
    <footer className="hmv-footer">
      <div className="hmv-container hmv-footer__inner">
        <p className="hmv-footer__source">{ui.footerSource}</p>
        <details className="hmv-footer__glossary">
          <summary>{ui.footerGlossary}</summary>
          <dl className="hmv-footer__terms">
            {termsFor(ui).map(([term, definition]) => (
              <div key={term}>
                <dt>{term}</dt>
                <dd>{definition}</dd>
              </div>
            ))}
          </dl>
        </details>
      </div>
    </footer>
  );
}
