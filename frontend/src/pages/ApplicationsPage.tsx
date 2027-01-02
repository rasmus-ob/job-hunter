import { useEffect, useState } from "react";
import { getApplications, isActive, type ApplicationSummary, type Writing } from "../api";
import { ApplicationView } from "../components/ApplicationView";
import { ErrorMessage } from "../components/ErrorMessage";
import { useAttempt } from "../useAttempt";

type Props = { id: string; writings: Writing[] };

/** All applications as tiles, or one of them when there is an id in the address. */
export function ApplicationsPage({ id, writings }: Props) {
  const [applications, setApplications] = useState<ApplicationSummary[] | null>(null);
  const [error, attempt] = useAttempt();
  const active = writings.filter(isActive);
  const ended = writings.length - active.length;

  // When the page opens, and every time a new one is finished
  useEffect(() => {
    void attempt(async () => setApplications(await getApplications()));
  }, [ended, attempt]);

  if (id) return <ApplicationView key={id} id={id} />;

  return (
    <div className="applications">
      <h1>{headline(applications, active.length)}</h1>
      <ErrorMessage text={error} />
      {applications?.length === 0 && active.length === 0 && (
        <p>
          Säg ja till ett jobb, så skriver Claude ett CV och ett brev åt dig.{" "}
          <a href="#/jobb">Välj jobb</a>
        </p>
      )}
      <ul className="tiles">
        {active.map((writing) => (
          <li key={writing.job_id} className="tile writing">
            <strong>{writing.title}</strong>
            <span>{writing.state === "writing" ? "Claude skriver" : "Väntar på sin tur"}</span>
          </li>
        ))}
        {applications?.map((application) => (
          <li key={application.id}>
            <a className="tile" href={`#/ansokningar/${application.id}`}>
              <strong>{application.title}</strong>
              <span>{application.employer}</span>
              <span>{formatTime(application.created)}</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

function headline(applications: ApplicationSummary[] | null, active: number) {
  if (!applications) return "Hämtar dina ansökningar";
  if (applications.length === 1) return "1 ansökan är klar";
  if (applications.length > 1) return `${applications.length} ansökningar är klara`;
  return active > 0 ? "Din första ansökan skrivs" : "Här hamnar dina ansökningar";
}

/** "2027-01-02_103109" becomes "2027-01-02 10:31". */
const formatTime = (created: string) =>
  created.replace(/^(.{10})_(..)(..).*$/, "$1 $2:$3");
