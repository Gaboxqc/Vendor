import { useEffect, useRef, useState } from "react";

/**
 * For the home page: true once the element has scrolled into view, and it stays true. Where the
 * browser can't tell (or in tests), it is true straight away, so nothing stays hidden.
 */
export function useReveal<T extends Element>() {
  const ref = useRef<T>(null);
  const [shown, setShown] = useState(() => typeof IntersectionObserver === "undefined");

  useEffect(() => {
    const element = ref.current;
    if (shown || element === null) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setShown(true);
          observer.disconnect();
        }
      },
      { threshold: 0.2 },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [shown]);

  return { ref, shown, reveal: shown ? "shown" : "hidden" } as const;
}

/** True when the person asked for less motion, or the browser can't tell. */
function prefersStill() {
  return (
    typeof window.matchMedia !== "function" ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

/** Counts from 0 up to `target` in about a second once `start` is true. Instant with less motion. */
export function useCountUp(target: number, start: boolean) {
  const [value, setValue] = useState(0);
  const still = prefersStill();

  useEffect(() => {
    if (!start || still) return;
    const began = performance.now();
    let frame = 0;
    const step = (now: number) => {
      const done = Math.min(1, (now - began) / 1100);
      setValue(target * (1 - (1 - done) ** 3));
      if (done < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, start, still]);

  return still ? target : value;
}
