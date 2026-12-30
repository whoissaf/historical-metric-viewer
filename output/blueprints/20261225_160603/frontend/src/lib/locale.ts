import { stringsFor, type Language, type UiStrings } from './glossary';

export const LANGUAGE_STORAGE_KEY = 'hmv:language';

/** Bahasa aktif untuk kode non-React (mis. mapping error di lib/api.ts). */
export function getActiveLanguage(): Language {
  try {
    const saved = window.localStorage.getItem(LANGUAGE_STORAGE_KEY);
    if (saved === 'id' || saved === 'en') return saved;
  } catch {
    // localStorage tidak tersedia.
  }
  if (typeof navigator !== 'undefined' && navigator.language.toLowerCase().startsWith('id')) {
    return 'id';
  }
  return 'en';
}

export function getActiveStrings(): UiStrings {
  return stringsFor(getActiveLanguage());
}
