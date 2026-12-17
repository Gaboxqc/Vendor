import { useEffect, useState } from "react";

/**
 * True once `waiting` has lasted `afterMs`. With no answer after a few seconds, the server is
 * probably waking up (decision 003), and the screen should say so.
 */
export function useSlow(waiting: boolean, afterMs: number): boolean {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!waiting) return;
    const timer = setTimeout(() => setSlow(true), afterMs);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [waiting, afterMs]);
  return slow;
}
