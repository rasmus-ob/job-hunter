import { useEffect, useState } from "react";
import {
  approveJob,
  getJobs,
  isActive,
  rejectJob,
  startSearch,
  undoReject,
  type Job,
  type Task,
  type Writing,
} from "../api";
import { Deck, type Choice } from "../components/Deck";
import { ErrorMessage } from "../components/ErrorMessage";
import { RejectReason } from "../components/RejectReason";
import { TaskStatus } from "../components/TaskStatus";
import { useAttempt } from "../useAttempt";

type Props = {
  task: Task;
  writings: Writing[];
  onTask: (task: Task) => void;
  onWritings: (writings: Writing[]) => void;
};

export function JobsPage({ task, writings, onTask, onWritings }: Props) {
  const [jobs, setJobs] = useState<Job[] | null>(null); // null = not loaded yet
  const [topId, setTopId] = useState("");
  const [showRejected, setShowRejected] = useState(false);
  const [justRejected, setJustRejected] = useState<Job | null>(null);
  const [error, attempt] = useAttempt();
  const searching = task.state === "running" && task.kind === "search";
  const ended = writings.filter((writing) => !isActive(writing)).length;

  // When the page opens, and every time the work in the background ends
  useEffect(() => {
    if (!searching) void attempt(async () => setJobs(await getJobs()));
  }, [searching, ended, attempt]);

  const change = (id: string, part: Partial<Job>) =>
    setJobs((jobs) => jobs && jobs.map((job) => (job.id === id ? { ...job, ...part } : job)));

  async function choose(job: Job, choice: Choice) {
    // The card is gone at once, and comes back if the backend says no
    change(job.id, { status: choice === "yes" ? "chosen" : "rejected" });
    setJustRejected(choice === "no" ? job : null);
    const worked = await attempt(async () => {
      if (choice === "yes") onWritings(await approveJob(job.id));
      else await rejectJob(job.id, "");
    });
    if (!worked) {
      change(job.id, { status: "seen" });
      setTopId(job.id);
      setJustRejected(null);
    }
  }

  const undo = (job: Job) =>
    attempt(async () => {
      change(job.id, await undoReject(job.id));
      setTopId(job.id);
      setJustRejected(null);
    });

  const giveReason = (job: Job, reason: string) =>
    attempt(async () => {
      await rejectJob(job.id, reason);
      setJustRejected(null);
    });

  const active = new Set(writings.filter(isActive).map((writing) => writing.job_id));
  const left = jobs?.filter((job) => job.status === "seen" && !active.has(job.id)) ?? [];
  // The card on top stays there when better jobs arrive, so that nobody chooses the wrong one
  const top = left.find((job) => job.id === topId) ?? left[0];
  if (top && top.id !== topId) setTopId(top.id);

  const rejected = jobs?.filter((job) => job.status === "rejected") ?? [];
  const failed = writings.filter(
    (writing) => writing.state === "failed" && left.some((job) => job.id === writing.job_id),
  );

  return (
    <div className="jobs">
      <section className="intro">
        <h1>{headline(jobs, left.length, searching)}</h1>
        <div className="choices">
          <button
            type="button"
            disabled={task.state === "running"}
            onClick={() => attempt(async () => onTask(await startSearch()))}
          >
            Sök nya jobb
          </button>
          {rejected.length > 0 && (
            <button
              type="button"
              className="quiet"
              aria-pressed={showRejected}
              onClick={() => setShowRejected(!showRejected)}
            >
              {showRejected ? "Tillbaka till korten" : `Nekade (${rejected.length})`}
            </button>
          )}
        </div>
        <ErrorMessage text={error} />
        {failed.map((writing) => (
          <ErrorMessage key={writing.job_id} text={`${writing.title}: ${writing.error}`} />
        ))}
        {(task.state === "running" || task.kind === "search") && <TaskStatus task={task} />}
      </section>

      {showRejected && rejected.length > 0 ? (
        <ul className="list card">
          {rejected.map((job) => (
            <li key={job.id} className="file">
              <div>
                <strong>{job.title}</strong>
                <p className="muted">
                  {job.employer} · {job.score}&nbsp;%
                </p>
              </div>
              <button
                type="button"
                className="second"
                aria-label={`Ångra ${job.title}`}
                onClick={() => undo(job)}
              >
                Ångra
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <div className="table">
          {top ? (
            <Deck top={top} jobs={left} onChoose={choose} />
          ) : (
            jobs && <p className="empty">{emptyText(searching, jobs.length)}</p>
          )}
          {justRejected ? (
            <RejectReason
              key={justRejected.id}
              title={justRejected.title}
              onReason={(reason) => giveReason(justRejected, reason)}
              onUndo={() => undo(justRejected)}
            />
          ) : (
            top && (
              <p className="why muted">Dra åt höger för ja, åt vänster för nej</p>
            )
          )}
        </div>
      )}
    </div>
  );
}

function headline(jobs: Job[] | null, left: number, searching: boolean) {
  if (!jobs) return "Hämtar dina jobb";
  if (left > 0) return left === 1 ? "1 jobb väntar på dig" : `${left} jobb väntar på dig`;
  return searching ? "Letar efter jobb åt dig" : "Redo för nya jobb?";
}

function emptyText(searching: boolean, jobs: number) {
  if (searching) return "Korten dyker upp här när Claude har läst annonserna.";
  if (jobs > 0) return "Du har gått igenom alla kort. Sök igen för att hitta nya.";
  return "Fyll i din profil och sök, så dyker jobben upp här.";
}
