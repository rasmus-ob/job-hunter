import { useEffect, useState } from "react";

const COUNT_MS = 1100;
const RADIUS = 80;
const LENGTH = 2 * Math.PI * RADIUS;

/** Decides the colors. Only a job with a bonus gets more than 100. */
export function matchLevel(score: number) {
  if (score > 100) return "legendary";
  return score >= 80 ? "great" : "okay";
}

/** The match in percent, inside a ring that fills while the number counts up. */
export function MatchScore({ score }: { score: number }) {
  const shown = useCountUp(score);
  const filled = Math.min(shown, 100) / 100;

  return (
    <div className="match" role="img" aria-label={`Matchar dig till ${score} procent`}>
      <svg viewBox="0 0 180 180" aria-hidden="true">
        <circle cx="90" cy="90" r={RADIUS} />
        <circle
          className="filled"
          cx="90"
          cy="90"
          r={RADIUS}
          strokeDasharray={LENGTH}
          strokeDashoffset={LENGTH * (1 - filled)}
        />
      </svg>
      <p aria-hidden="true">
        {shown}
        <small>%</small>
      </p>
    </div>
  );
}

/** Count from 0 to the number, fast at first and slower at the end. */
function useCountUp(target: number) {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [shown, setShown] = useState(still ? target : 0);

  useEffect(() => {
    if (still) return setShown(target);
    const start = performance.now();
    let frame = requestAnimationFrame(function step(now) {
      const part = Math.min(Math.max(now - start, 0) / COUNT_MS, 1);
      setShown(Math.round(target * (1 - (1 - part) ** 4)));
      if (part < 1) frame = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(frame);
  }, [target, still]);

  return shown;
}
