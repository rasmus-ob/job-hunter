import type { Job } from "../api";
import { MatchScore } from "./MatchScore";

/** What is written on a card in the deck. */
export function JobCard({ job }: { job: Job }) {
  const place = [job.employer, job.municipality].filter(Boolean).join(" · ");
  const deadline = job.deadline && `Sök senast ${job.deadline}`;
  const tags = [job.employment_type, job.working_hours, deadline];

  return (
    <>
      <div className="hero">
        <MatchScore score={job.score} label={`Matchar dig till ${job.score} procent`} />
        {job.score > 100 && <p className="legend">Legendarisk match</p>}
      </div>

      <div className="content">
        <div>
          <h2>{job.title}</h2>
          <p className="muted">{place}</p>
        </div>
        <ul className="tags">
          {tags.filter(Boolean).map((tag) => (
            <li key={tag}>{tag}</li>
          ))}
        </ul>
        <p>{job.reason}</p>

        <dl>
          <Row label="Dina meriter" items={job.merits ? [job.merits] : []} />
          <Row label="Saknas" items={job.missing} />
          <Row label="Saknas delvis" items={job.partly_missing} />
          <Row label="Kolla själv" items={job.unclear} />
        </dl>

        <details>
          <summary>Läs annonsen</summary>
          <p className="description">{job.description}</p>
          <a href={job.url} target="_blank" rel="noreferrer">
            Öppna hos Arbetsförmedlingen
          </a>
        </details>
      </div>
    </>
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
