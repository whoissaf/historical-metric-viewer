import { useId } from 'react';
import { Calendar } from 'lucide-react';

interface DateRangePickerProps {
  label: string;
  startLabel: string;
  endLabel: string;
  helperText: string;
  startDate: string;
  endDate: string;
  onStartChange: (value: string) => void;
  onEndChange: (value: string) => void;
  error?: string | null;
  disabled?: boolean;
  startTestId?: string;
  endTestId?: string;
  helperTestId?: string;
}

export function DateRangePicker({
  label,
  startLabel,
  endLabel,
  helperText,
  startDate,
  endDate,
  onStartChange,
  onEndChange,
  error,
  disabled = false,
  startTestId,
  endTestId,
  helperTestId,
}: DateRangePickerProps) {
  const groupId = useId();
  const startId = `${groupId}-start`;
  const endId = `${groupId}-end`;
  const helperId = `${groupId}-helper`;
  const errorId = `${groupId}-error`;

  return (
    <fieldset className="hmv-field hmv-daterange" disabled={disabled}>
      <legend className="hmv-field__label">{label}</legend>
      <div className="hmv-daterange__inputs">
        <div className="hmv-date-input">
          <label className="hmv-date-input__label" htmlFor={startId}>
            {startLabel}
          </label>
          <div className={`hmv-date-input__control ${error ? 'is-error' : ''}`}>
            <Calendar className="hmv-icon" size={16} strokeWidth={2} aria-hidden="true" />
            <input
              id={startId}
              data-testid={startTestId}
              type="date"
              value={startDate}
              onChange={(event) => onStartChange(event.target.value)}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? errorId : helperId}
            />
          </div>
        </div>
        <div className="hmv-date-input">
          <label className="hmv-date-input__label" htmlFor={endId}>
            {endLabel}
          </label>
          <div className={`hmv-date-input__control ${error ? 'is-error' : ''}`}>
            <Calendar className="hmv-icon" size={16} strokeWidth={2} aria-hidden="true" />
            <input
              id={endId}
              data-testid={endTestId}
              type="date"
              value={endDate}
              onChange={(event) => onEndChange(event.target.value)}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? errorId : helperId}
            />
          </div>
        </div>
      </div>
      <p
        id={error ? errorId : helperId}
        data-testid={helperTestId}
        className={`hmv-field__helper ${error ? 'is-error' : ''}`}
        aria-live="polite"
      >
        {error ?? helperText}
      </p>
    </fieldset>
  );
}
