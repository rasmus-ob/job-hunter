import { useEffect, useState } from "react";
import { getJobs, rejectJob, startApplications, startSearch, type Job, type Task } from "../api";
import { ErrorMessage } from "../components/ErrorMessage";
import { JobCard } from "../components/JobCard";
import { useAttempt } from "../useAttempt";

const TABS: { status: Job["status"]; label: string; empty: string }[] = [
  {
    status: "seen",
    label: "Att välja",
    empty: "Inga jobb att välja mellan. Fyll i din profil och sök efter nya jobb.",
  },
  { status: "chosen", label: "Har ansökan", empty: "Du har inte skrivit någon ansökan än." },
  { status: "rejected", label: "Nekade", empty: "Du har inte nekat något jobb." },
];

type Props = { running: boolean; onTask: (task: Task) => void };

export function JobsPage({ running, onTask }: Props) {
  const [jobs, setJobs] = useState<Job[] | null>(null); // null = not loaded yet
  const [tab, setTab] = useState<Job["status"]>("seen");
  const [selected, setSelected] = useState<string[]>([]);
  const [error, attempt] = useAttempt();

  // When the page opens, and every time the work in the background ends
  useEffect(() => {
    if (!running) void attempt(async () => setJobs(await getJobs()));
  }, [running, attempt]);

  const reject = (id: string, reason: string) =>
    attempt(async () => {
      const changed = await rejectJob(id, reason);
      setJobs((jobs) => jobs && jobs.map((job) => (job.id === id ? changed : job)));
      setSelected((selected) => selected.filter((item) => item !== id));
    });

  const write = () =>
    attempt(async () => {
      onTask(await startApplications(selected));
      setSelected([]);
      window.scrollTo({ top: 0 });
    });

  const shown = jobs?.filter((job) => job.status === tab) ?? [];

  return (
    <>
      <div className="title">
        <h1>Jobb</h1>
        <button
          type="button"
          disabled={running}
          onClick={() => attempt(async () => onTask(await startSearch()))}
        >
          Sök nya jobb
        </button>
      </div>
      <ErrorMessage text={error} />

      <div className="tabs" role="group" aria-label="Visa jobb">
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
      </div>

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
