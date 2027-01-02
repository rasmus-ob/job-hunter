import { useState, type FormEvent } from "react";
import type { Job } from "../api";

type Props = {
  job: Job;
  selected: boolean;
  onSelect: (selected: boolean) => void;
  onReject: (reason: string) => Promise<unknown>;
};

export function JobCard({ job, selected, onSelect, onReject }: Props) {
  const facts = [job.employer, job.municipality, job.employment_type, job.working_hours];

  return (
    <article className={selected ? "job selected" : "job"}>
      <p className="score" aria-label={`${job.score} poäng av 100`}>
        {job.score}
        <small>av 100</small>
      </p>

      <div className="content">
        <h2>{job.title}</h2>
        <p className="facts">{facts.filter(Boolean).join(" · ")}</p>
        <p>{job.reason}</p>

        <dl>
          <Row label="Dina meriter" items={[job.merits || "Inget som är relevant för jobbet"]} />
          <Row label="Saknas" items={job.missing} />
          <Row label="Saknas delvis" items={job.partly_missing} />
          <Row label="Kolla själv" items={job.unclear} />
          <Row label="Sök senast" items={job.deadline ? [job.deadline] : []} />
        </dl>

        <details>
          <summary>Läs annonsen</summary>
          <p className="description">{job.description}</p>
          <a href={job.url} target="_blank" rel="noreferrer">
            Öppna hos Arbetsförmedlingen
          </a>
        </details>

        {job.status === "seen" && (
          <div className="choices">
            <label className="choose">
              <input
                type="checkbox"
                checked={selected}
                onChange={(event) => onSelect(event.target.checked)}
              />
              Vill söka
            </label>
            <Reject title={job.title} onReject={onReject} />
          </div>
        )}
      </div>
    </article>
  );
}

function Row({ label, items }: { label: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <div>
      <dt>{label}</dt>
      {items.map((item, index) => (
        <dd key={index}>{item}</dd>
      ))}
    </div>
  );
}

/** A button that first asks for the reason, since the next search learns from it. */
function Reject({ title, onReject }: { title: string; onReject: Props["onReject"] }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [sending, setSending] = useState(false);

  if (!open) {
    return (
      <button type="button" className="quiet" onClick={() => setOpen(true)}>
        Inte intresserad
      </button>
    );
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    await onReject(reason);
    // The card is gone if it worked
    setSending(false);
  }

  return (
    <form className="reject" onSubmit={submit}>
      <label>
        Varför inte? Du kan hoppa över frågan.
        <input
          autoFocus
          value={reason}
          maxLength={500}
          aria-label={`Varför inte ${title}?`}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      <button type="submit" disabled={sending}>
        Neka jobbet
      </button>
      <button type="button" className="quiet" onClick={() => setOpen(false)}>
        Avbryt
      </button>
    </form>
  );
}
