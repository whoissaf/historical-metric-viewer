import { useLanguage } from '../../hooks/useLanguage';
import { useUi } from '../../hooks/useLanguage';
import type { Language } from '../../lib/glossary';

export function LanguageToggle() {
  const { language, setLanguage } = useLanguage();
  const ui = useUi();

  return (
    <div
      className="hmv-toggle-group"
      data-testid="language-toggle"
      role="group"
      aria-label={ui.languageToggle}
    >
      {(['id', 'en'] as Language[]).map((option) => (
        <button
          key={option}
          type="button"
          className={`hmv-toggle-group__option ${language === option ? 'is-selected' : ''}`}
          aria-pressed={language === option}
          data-testid={`language-${option}`}
          onClick={() => setLanguage(option)}
        >
          {option.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
