import { useEffect, useState } from "react";
import { getApplications, type ApplicationSummary } from "../api";
import { ApplicationView } from "../components/ApplicationView";
import { ErrorMessage } from "../components/ErrorMessage";
import { useAttempt } from "../useAttempt";

type Props = { id: string; written: number }; // written = finished since the server started

/** The list of applications, or one of them when there is an id in the address. */
export function ApplicationsPage({ id, written }: Props) {
  const [applications, setApplications] = useState<ApplicationSummary[] | null>(null);
  const [error, attempt] = useAttempt();

  // When the page opens, and every time a new one is finished
  useEffect(() => {
    void attempt(async () => setApplications(await getApplications()));
  }, [written, attempt]);

  if (id) return <ApplicationView key={id} id={id} />;

  return (
    <>
      <div className="title">
        <h1>Ansökningar</h1>
      </div>
      <ErrorMessage text={error} />
      {applications?.length === 0 && (
        <p className="empty">
          Du har inga ansökningar än. <a href="#/jobb">Välj jobb att söka</a>
        </p>
      )}
      {applications && applications.length > 0 && (
        <ul className="list card">
          {applications.map((application) => (
            <li key={application.id}>
              <a href={`#/ansokningar/${application.id}`}>{application.title}</a>
              <p className="muted">
                {application.employer} · {formatTime(application.created)}
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

/** "2027-01-02_103109" becomes "2027-01-02 10:31". */
const formatTime = (created: string) =>
  created.replace(/^(.{10})_(..)(..).*$/, "$1 $2:$3");
