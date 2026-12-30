import { createContext, createElement, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { stringsFor, type Language, type UiStrings } from '../lib/glossary';
import { getActiveLanguage, LANGUAGE_STORAGE_KEY } from '../lib/locale';

function detectDefaultLanguage(): Language {
  return getActiveLanguage();
}

interface LanguageContextValue {
  language: Language;
  setLanguage: (next: Language) => void;
  ui: UiStrings;
}

const LanguageContext = createContext<LanguageContextValue>({
  language: 'id',
  setLanguage: () => {},
  ui: stringsFor('id'),
});

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(detectDefaultLanguage);

  const setLanguage = useCallback((next: Language) => {
    setLanguageState(next);
    try {
      window.localStorage.setItem(LANGUAGE_STORAGE_KEY, next);
    } catch {
      // Preferensi opsional: toggle tetap bekerja tanpa localStorage.
    }
    if (typeof document !== 'undefined') document.documentElement.lang = next;
  }, []);

  const value = useMemo<LanguageContextValue>(
    () => ({ language, setLanguage, ui: stringsFor(language) }),
    [language, setLanguage]
  );

  return createElement(LanguageContext.Provider, { value }, children);
}

export function useLanguage(): LanguageContextValue {
  return useContext(LanguageContext);
}

export function useUi(): UiStrings {
  return useContext(LanguageContext).ui;
}
