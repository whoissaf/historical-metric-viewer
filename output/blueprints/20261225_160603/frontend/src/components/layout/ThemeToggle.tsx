import { useTheme } from '../../hooks/useTheme';
import { useUi } from '../../hooks/useLanguage';

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  const ui = useUi();
  const isDark = theme === 'dark';

  return (
    <button
      type="button"
      className="hmv-theme-toggle"
      data-testid="theme-toggle"
      data-theme={theme}
      aria-label={isDark ? ui.themeLight : ui.themeDark}
      title={isDark ? ui.themeLight : ui.themeDark}
      onClick={toggleTheme}
    >
      <span aria-hidden="true">{isDark ? '☀️' : '🌙'}</span>
    </button>
  );
}
