import type { ReactNode } from 'react';

export type BadgeVariant =
  | 'dataset'
  | 'freshness-ok'
  | 'freshness-warn'
  | 'freshness-block'
  | 'freshness-unavailable'
  | 'anomaly'
  | 'rule';

interface BadgeProps {
  variant: BadgeVariant;
  icon?: ReactNode;
  testId?: string;
  state?: string;
  children: ReactNode;
  className?: string;
}

export function Badge({ variant, icon, testId, state, children, className = '' }: BadgeProps) {
  return (
    <span
      data-testid={testId}
      data-state={state}
      className={`hmv-badge hmv-badge--${variant} ${className}`.trim()}
    >
      {icon && (
        <span className="hmv-badge__icon" aria-hidden="true">
          {icon}
        </span>
      )}
      {children}
    </span>
  );
}
