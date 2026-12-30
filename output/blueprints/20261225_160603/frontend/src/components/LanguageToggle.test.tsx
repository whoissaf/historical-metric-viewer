import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { LanguageProvider, useUi } from '../hooks/useLanguage';
import { LanguageToggle } from './layout/LanguageToggle';

function Probe() {
  const ui = useUi();
  return (
    <>
      <p data-testid="probe">{ui.datasetBadge}</p>
      <span data-testid="dataset-badge">{ui.datasetBadge}</span>
    </>
  );
}

describe('LanguageToggle', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.lang = '';
  });

  afterEach(() => cleanup());

  it('toggle ID -> EN mengubah semua string & data-testid tetap sama', () => {
    render(
      <LanguageProvider>
        <LanguageToggle />
        <Probe />
      </LanguageProvider>
    );
    const toggle = screen.getByTestId('language-toggle');
    expect(toggle).toBeTruthy();
    fireEvent.click(screen.getByTestId('language-id'));
    expect(screen.getByTestId('dataset-badge').textContent).toBe('Dataset Sampel');
    expect(screen.getByTestId('probe').textContent).toBe('Dataset Sampel');

    fireEvent.click(screen.getByTestId('language-en'));
    expect(screen.getByTestId('probe').textContent).toBe('Sample Dataset');
    expect(screen.getByTestId('language-toggle')).toBeTruthy();
    expect(screen.getByTestId('language-en').getAttribute('aria-pressed')).toBe('true');
    expect(window.localStorage.getItem('hmv:language')).toBe('en');
    expect(document.documentElement.lang).toBe('en');
  });

  it('membaca preferensi tersimpan dari localStorage', () => {
    window.localStorage.setItem('hmv:language', 'en');
    render(
      <LanguageProvider>
        <LanguageToggle />
        <Probe />
      </LanguageProvider>
    );
    expect(screen.getByTestId('probe').textContent).toBe('Sample Dataset');
  });
});
