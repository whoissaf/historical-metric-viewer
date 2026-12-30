import { createElement } from 'react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { ThemeProvider, useTheme } from './useTheme';
import { ThemeToggle } from '../components/layout/ThemeToggle';

function Probe() {
  const { theme } = useTheme();
  return createElement('p', { 'data-testid': 'theme-probe' }, theme);
}

function App() {
  return createElement(ThemeProvider, null, createElement(ThemeToggle), createElement(Probe));
}

describe('useTheme', () => {
  beforeEach(() => {
    window.localStorage.clear();
    delete document.documentElement.dataset.theme;
  });

  afterEach(() => cleanup());

  it('toggle light -> dark menyimpan preferensi & menerapkan data-theme', () => {
    render(createElement(App));
    expect(screen.getByTestId('theme-probe').textContent).toBe('light');
    expect(screen.getByTestId('theme-toggle').getAttribute('data-theme')).toBe('light');

    fireEvent.click(screen.getByTestId('theme-toggle'));
    expect(screen.getByTestId('theme-probe').textContent).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
    expect(window.localStorage.getItem('hmv:theme')).toBe('dark');

    fireEvent.click(screen.getByTestId('theme-toggle'));
    expect(screen.getByTestId('theme-probe').textContent).toBe('light');
    expect(window.localStorage.getItem('hmv:theme')).toBe('light');
  });

  it('persist preference dari localStorage saat refresh', () => {
    window.localStorage.setItem('hmv:theme', 'dark');
    render(createElement(App));
    expect(screen.getByTestId('theme-probe').textContent).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
  });

  it('respect prefers-color-scheme bila belum ada preferensi', () => {
    const original = window.matchMedia;
    window.matchMedia = ((query: string) => ({
      matches: query.includes('dark'),
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    })) as typeof window.matchMedia;
    try {
      render(createElement(App));
      expect(screen.getByTestId('theme-probe').textContent).toBe('dark');
    } finally {
      window.matchMedia = original;
    }
  });
});
