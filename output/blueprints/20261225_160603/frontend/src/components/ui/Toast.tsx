import { Check } from 'lucide-react';

interface ToastProps {
  message: string | null;
}

export function Toast({ message }: ToastProps) {
  return (
    <div className="hmv-toast-region" role="status" aria-live="polite" aria-atomic="true">
      {message && (
        <div className="hmv-toast" data-testid="toast">
          <Check className="hmv-icon" size={16} strokeWidth={2} aria-hidden="true" />
          <span>{message}</span>
        </div>
      )}
    </div>
  );
}
