import { useEffect, useState } from "react";

/** Whole seconds left until `target` (epoch ms); 0 once passed or when null. */
export function useCountdown(target: number | null | undefined): number {
  const remaining = () => (target ? Math.max(Math.ceil((target - Date.now()) / 1000), 0) : 0);
  const [left, setLeft] = useState(remaining);

  useEffect(() => {
    setLeft(remaining());
    if (!target) return;
    const id = setInterval(() => {
      const r = remaining();
      setLeft(r);
      if (r === 0) clearInterval(id);
    }, 1000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target]);

  return left;
}

export const formatSeconds = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
