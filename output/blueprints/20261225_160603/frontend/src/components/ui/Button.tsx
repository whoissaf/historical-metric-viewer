import type { ButtonHTMLAttributes, MouseEvent, ReactNode } from 'react';
import { Loader2 } from 'lucide-react';

type Variant = 'primary' | 'secondary' | 'ghost';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: 'sm' | 'md';
  loading?: boolean;
  icon?: ReactNode;
  testId?: string;
  children: ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  testId,
  children,
  disabled,
  className = '',
  type = 'button',
  onClick,
  ...rest
}: ButtonProps) {
  const isDisabled = Boolean(disabled || loading);
  return (
    <button
      type={type}
      data-testid={testId}
      className={`hmv-btn hmv-btn--${variant} hmv-btn--${size} ${className}`.trim()}
      aria-disabled={isDisabled ? 'true' : undefined}
      aria-busy={loading ? 'true' : undefined}
      onClick={(event: MouseEvent<HTMLButtonElement>) => {
        if (isDisabled) {
          event.preventDefault();
          return;
        }
        onClick?.(event);
      }}
      {...rest}
    >
      {loading ? (
        <Loader2 className="hmv-icon hmv-spin" aria-hidden="true" size={16} strokeWidth={2} />
      ) : (
        icon && <span className="hmv-btn__icon" aria-hidden="true">{icon}</span>
      )}
      <span>{children}</span>
    </button>
  );
}
