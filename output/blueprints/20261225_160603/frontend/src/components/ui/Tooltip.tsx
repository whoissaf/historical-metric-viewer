import { useId, useState, type ReactNode } from 'react';

interface TooltipProps {
  content: string;
  children: ReactNode;
  align?: 'start' | 'end';
  focusable?: boolean;
}

export function Tooltip({ content, children, align = 'start', focusable = true }: TooltipProps) {
  const [visible, setVisible] = useState(false);
  const id = useId();

  return (
    <span
      className="hmv-tooltip"
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
      onFocus={() => setVisible(true)}
      onBlur={() => setVisible(false)}
      onKeyDown={(event) => {
        if (event.key === 'Escape') setVisible(false);
      }}
    >
      <span
        className="hmv-tooltip__trigger"
        tabIndex={focusable ? 0 : undefined}
        aria-describedby={id}
      >
        {children}
      </span>
      <span
        id={id}
        role="tooltip"
        className={`hmv-tooltip__pop hmv-tooltip__pop--${align} ${visible ? 'is-visible' : ''}`}
      >
        {content}
      </span>
    </span>
  );
}
