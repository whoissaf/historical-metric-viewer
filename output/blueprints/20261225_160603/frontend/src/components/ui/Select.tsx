import { useId, useLayoutEffect, useRef } from 'react';
import { ChevronDown } from 'lucide-react';
import type { MetricOption } from '../../lib/types';

interface SelectProps {
  label: string;
  options: MetricOption[];
  value: string;
  onChange: (value: string) => void;
  helperText: string;
  error?: string | null;
  disabled?: boolean;
  testId?: string;
  helperTestId?: string;
}

export function Select({
  label,
  options,
  value,
  onChange,
  helperText,
  error,
  disabled = false,
  testId,
  helperTestId,
}: SelectProps) {
  const id = useId();
  const controlRef = useRef<HTMLSelectElement>(null);
  const helperId = `${id}-helper`;
  const errorId = `${id}-error`;
  const selected = options.find((option) => option.metric_name === value);
  const description = error ?? selected?.description ?? helperText;

  useLayoutEffect(() => {
    if (value === '' && controlRef.current) {
      controlRef.current.selectedIndex = -1;
    }
  }, [value, options]);

  return (
    <div className="hmv-field">
      <label className="hmv-field__label" htmlFor={id}>
        {label}
      </label>
      <div className={`hmv-select ${error ? 'is-error' : ''}`}>
        <select
          ref={controlRef}
          id={id}
          data-testid={testId}
          className="hmv-select__control"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          disabled={disabled}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : helperId}
        >
          {options.map((option) => (
            <option key={option.metric_name} value={option.metric_name}>
              {option.metric_name}
            </option>
          ))}
        </select>
        <ChevronDown className="hmv-icon hmv-select__chevron" size={16} strokeWidth={2} aria-hidden="true" />
      </div>
      <p
        id={error ? errorId : helperId}
        data-testid={helperTestId}
        className={`hmv-field__helper ${error ? 'is-error' : ''}`}
        aria-live="polite"
      >
        {description}
      </p>
    </div>
  );
}
