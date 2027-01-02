import { useCallback, useEffect, useState } from "react";
import {
  errorText,
  getJobs,
  getTask,
  rejectJob,
  startApplications,
  startSearch,
  type Job,
  type Task,
} from "../api";
import { JobCard } from "../components/JobCard";
import { TaskStatus } from "../components/TaskStatus";

const TABS: { status: Job["status"]; label: string; empty: string }[] = [
  { status: "seen", label: "Att välja", empty: "Inga jobb att välja mellan. Sök efter nya jobb." },
  { status: "chosen", label: "Har ansökan", empty: "Du har inte skrivit någon ansökan än." },
  { status: "rejected", label: "Nekade", empty: "Du har inte nekat något jobb." },
];

export function JobsPage() {
  const [jobs, setJobs] = useState<Job[] | null>(null); // null = not loaded yet
  const [task, setTask] = useState<Task | null>(null);
  const [tab, setTab] = useState<Job["status"]>("seen");
  const [selected, setSelected] = useState<string[]>([]);
  const [error, setError] = useState("");

  const running = task?.state === "running";

  /** Run something that talks to the backend, and show the error if it fails. */
  const attempt = useCallback(async (action: () => Promise<void>) => {
    try {
      await action();
      setError("");
    } catch (error) {
      setError(errorText(error));
    }
  }, []);

  // When the page opens, and every time the work in the background ends
  useEffect(() => {
    if (!running) void attempt(async () => setJobs(await getJobs()));
  }, [running, attempt]);

  // Work may already be running when the page opens
  useEffect(() => {
    void attempt(async () => setTask(await getTask()));
  }, [attempt]);

  // Ask how far the work has come, every second until it ends
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => {
      void attempt(async () => setTask(await getTask()));
    }, 1000);
    return () => clearInterval(timer);
  }, [running, attempt]);

  const reject = (id: string, reason: string) =>
    attempt(async () => {
      const changed = await rejectJob(id, reason);
      setJobs((jobs) => jobs && jobs.map((job) => (job.id === id ? changed : job)));
      setSelected((selected) => selected.filter((item) => item !== id));
    });

  const write = () =>
    attempt(async () => {
      setTask(await startApplications(selected));
      setSelected([]);
      window.scrollTo({ top: 0 });
    });

  const shown = jobs?.filter((job) => job.status === tab) ?? [];

  return (
    <>
      <header>
        <h1>Job Hunter</h1>
        <button
          type="button"
          disabled={running}
          onClick={() => attempt(async () => setTask(await startSearch()))}
        >
          Sök nya jobb
        </button>
      </header>

      <main>
        {error && (
          <p className="status failed" role="alert">
            {error}
          </p>
        )}
        {task && <TaskStatus task={task} />}

        <nav aria-label="Visa jobb">
          {TABS.map(({ status, label }) => (
            <button
              key={status}
              type="button"
              aria-pressed={tab === status}
              onClick={() => setTab(status)}
            >
              {label} ({jobs?.filter((job) => job.status === status).length ?? 0})
            </button>
          ))}
        </nav>

        {shown.map((job) => (
          <JobCard
            key={job.id}
            job={job}
            selected={selected.includes(job.id)}
            onSelect={(on) =>
              setSelected((ids) => (on ? [...ids, job.id] : ids.filter((id) => id !== job.id)))
            }
            onReject={(reason) => reject(job.id, reason)}
          />
        ))}
        {jobs && shown.length === 0 && (
          <p className="empty">{TABS.find(({ status }) => status === tab)?.empty}</p>
        )}
      </main>

      {selected.length > 0 && (
        <footer>
          <p>{selected.length === 1 ? "1 jobb valt" : `${selected.length} jobb valda`}</p>
          <button type="button" disabled={running} onClick={write}>
            Skriv CV och brev
          </button>
        </footer>
      )}
    </>
  );
}
