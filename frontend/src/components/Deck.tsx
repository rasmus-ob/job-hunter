import { useEffect, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import type { Job } from "../api";
import { JobCard } from "./JobCard";
import { matchLevel } from "./MatchScore";

export type Choice = "yes" | "no";

const FAR_ENOUGH = 110; // Pixels to drag a card before it counts as a choice
const FAST_ENOUGH = 0.6; // Pixels per millisecond, for a quick flick
const LEAVE_MS = 280; // The same as the transition of .job in styles.css
const VISIBLE = 3; // The card on top and the edges of two more

type Props = { top: Job; jobs: Job[]; onChoose: (job: Job, choice: Choice) => void };

/** A pile of jobs. Drag the top card, press a button or use the arrow keys. */
export function Deck({ top, jobs, onChoose }: Props) {
  const [drag, setDrag] = useState(0); // Pixels to the right, negative to the left
  const [leaving, setLeaving] = useState<Choice | null>(null);
  const start = useRef<{ x: number; y: number; time: number; dragging: boolean } | null>(null);

  const pile = [top, ...jobs.filter((job) => job !== top)].slice(0, VISIBLE);

  function choose(choice: Choice) {
    if (leaving) return;
    setLeaving(choice);
    setTimeout(() => {
      setLeaving(null);
      setDrag(0);
      onChoose(top, choice);
    }, LEAVE_MS);
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const typing = (event.target as Element).closest?.("input, textarea, select");
      if (typing || event.repeat || event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.key === "ArrowRight") choose("yes");
      if (event.key === "ArrowLeft") choose("no");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  function onDown(event: PointerEvent) {
    if (leaving || event.button !== 0 || (event.target as Element).closest("a, summary")) return;
    start.current = { x: event.clientX, y: event.clientY, time: event.timeStamp, dragging: false };
  }

  function onMove(event: PointerEvent) {
    const from = start.current;
    if (!from) return;
    const x = event.clientX - from.x;
    // A movement up or down scrolls the card instead
    if (!from.dragging && Math.abs(x) > 8 && Math.abs(x) > Math.abs(event.clientY - from.y)) {
      from.dragging = true;
      event.currentTarget.setPointerCapture(event.pointerId);
    }
    if (from.dragging) setDrag(x);
  }

  function onUp(event: PointerEvent) {
    const from = start.current;
    start.current = null;
    if (!from?.dragging) return;
    const x = event.clientX - from.x;
    const speed = Math.abs(x) / (event.timeStamp - from.time);
    if (Math.abs(x) > FAR_ENOUGH || (Math.abs(x) > 40 && speed > FAST_ENOUGH)) {
      choose(x > 0 ? "yes" : "no");
    } else {
      setDrag(0);
    }
  }

  function onCancel() {
    start.current = null;
    setDrag(0);
  }

  // 0 when the card lies still and 1 when it has been dragged far enough
  const progress = leaving ? 1 : Math.min(Math.abs(drag) / FAR_ENOUGH, 1);
  const toward = leaving ?? (drag > 0 ? "yes" : "no");

  function position(depth: number): CSSProperties {
    if (depth > 0) {
      const back = depth - progress; // The cards behind move forward while the top one leaves
      return {
        zIndex: -depth,
        transform: `translateY(${back * 0.875}rem) scale(${1 - back * 0.05})`,
      };
    }
    if (leaving) {
      const side = leaving === "yes" ? 1 : -1;
      return { transform: `translateX(${side * 120}vw) rotate(${side * 20}deg)` };
    }
    return { transform: `translateX(${drag}px) rotate(${drag / 24}deg)` };
  }

  return (
    <div className="deck">
      <div className="pile">
        {pile.map((job, depth) => (
          <article
            key={job.id}
            className={`job ${matchLevel(job.score)} ${drag && !leaving ? "dragging" : ""}`}
            data-depth={depth}
            inert={depth > 0}
            style={position(depth)}
            {...(depth === 0 && {
              onPointerDown: onDown,
              onPointerMove: onMove,
              onPointerUp: onUp,
              onPointerCancel: onCancel,
            })}
          >
            {/* The cards behind are only colors until it is their turn */}
            {depth === 0 && (
              <>
                <div className="scroll" tabIndex={0} aria-label={job.title} role="group">
                  <JobCard job={job} />
                </div>
                <p className={`stamp ${toward}`} style={{ opacity: progress }} aria-hidden="true">
                  {toward === "yes" ? "Sök!" : "Nej"}
                </p>
              </>
            )}
          </article>
        ))}
      </div>

      <div className="decide">
        <button type="button" className="no" onClick={() => choose("no")}>
          Nej tack
        </button>
        <button type="button" className="yes" onClick={() => choose("yes")}>
          Sök jobbet
        </button>
      </div>
    </div>
  );
}
