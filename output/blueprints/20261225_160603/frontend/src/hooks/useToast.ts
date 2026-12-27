import { useCallback, useEffect, useRef, useState } from 'react';

const TOAST_DURATION_MS = 5000;

export function useToast() {
  const [message, setMessage] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  const clear = useCallback(() => {
    if (timer.current !== null) window.clearTimeout(timer.current);
    timer.current = null;
    setMessage(null);
  }, []);

  const show = useCallback(
    (text: string) => {
      if (timer.current !== null) window.clearTimeout(timer.current);
      setMessage(text);
      timer.current = window.setTimeout(() => {
        timer.current = null;
        setMessage(null);
      }, TOAST_DURATION_MS);
    },
    []
  );

  useEffect(() => () => {
    if (timer.current !== null) window.clearTimeout(timer.current);
  }, []);

  return { message, show, clear };
}
