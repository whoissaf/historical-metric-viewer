import type { ReactNode } from 'react';
import { AlertCircle, AlertTriangle, Info } from 'lucide-react';

type Variant = 'info' | 'warning' | 'error';

interface AlertProps {
  variant: Variant;
  title?: string;
  description: string;
  action?: ReactNode;
  testId?: string;
}

const ICONS = {
  info: Info,
  warning: AlertTriangle,
  error: AlertCircle,
} as const;

export function Alert({ variant, title, description, action, testId }: AlertProps) {
  const Icon = ICONS[variant];
  return (
    <div
      data-testid={testId}
      className={`hmv-alert hmv-alert--${variant}`}
      role={variant === 'error' ? 'alert' : 'status'}
      aria-live={variant === 'error' ? 'assertive' : 'polite'}
    >
      <Icon className="hmv-icon" size={16} strokeWidth={2} aria-hidden="true" />
      <div className="hmv-alert__body">
        {title && <p className="hmv-alert__title">{title}</p>}
        <p className="hmv-alert__description">{description}</p>
        {action && <div className="hmv-alert__action">{action}</div>}
      </div>
    </div>
  );
}
