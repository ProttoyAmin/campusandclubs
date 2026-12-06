// use-shake-document.ts
import { useCallback, useEffect, useRef } from "react";

/**
 * Discord-style "you have unsaved changes" shake: the whole screen jerks
 * side to side several times and settles.
 *
 * It animates `transform` on <body>. A transform also makes body the
 * containing block for fixed/sticky children, so headers, sidebars and the
 * snackbar shake with the page instead of staying still (which is what the
 * old `left` animation did, leaving only the scrolled content moving).
 */
export function useShakeDocument(duration = 650, intensity = 12) {
  const animRef = useRef<Animation | null>(null);

  const shake = useCallback(() => {
    navigator.vibrate?.([60, 40, 60]); // Android only; iOS ignores it

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (animRef.current?.playState === "running") return;

    const i = intensity;
    // Fast alternating jerks that die down.
    const offsets = [0, -i, i, -i, i * 0.9, -i * 0.8, i * 0.6, -i * 0.4, i * 0.2, 0];
    animRef.current = document.body.animate(
      offsets.map((x) => ({ transform: `translate3d(${x}px, 0, 0)` })),
      { duration, easing: "linear" },
    );
  }, [duration, intensity]);

  useEffect(() => () => animRef.current?.cancel(), []);

  return shake;
}
