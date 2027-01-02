import { useState, type ChangeEvent } from "react";
import { removeDocument, startReading, uploadFile, type Profile, type Task } from "../api";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { NewCvForm } from "./NewCvForm";

type Props = {
  profile: Profile;
  running: boolean; // Something is running in the background
  onProfile: (profile: Profile) => void;
  onTask: (task: Task) => void;
};

/** The CV and the other documents, and the button that lets Claude read them. */
export function Files({ profile, running, onProfile, onTask }: Props) {
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);
  const [writing, setWriting] = useState(false);

  async function upload(event: ChangeEvent<HTMLInputElement>, kind: "cv" | "document") {
    const input = event.target;
    setBusy(true);
    await attempt(async () => {
      for (const file of input.files ?? []) onProfile(await uploadFile(file, kind));
    });
    setBusy(false);
    input.value = ""; // So that the same file can be chosen again
  }

  const locked = busy || running;
  return (
    <section className="card">
      <h2>CV och dokument</h2>
      <ErrorMessage text={error} />

      <div className="file">
        <p>{profile.cv ? <strong>{profile.cv}</strong> : "Du har inte lagt till något CV än."}</p>
        <label className={locked ? "button second disabled" : "button second"}>
          {profile.cv ? "Byt CV" : "Välj CV"}
          <input
            type="file"
            accept=".pdf,.txt"
            disabled={locked}
            onChange={(event) => upload(event, "cv")}
          />
        </label>
      </div>
      {!profile.cv && !writing && (
        <button type="button" className="second" onClick={() => setWriting(true)}>
          Jag har inget CV, gör ett åt mig
        </button>
      )}
      {!profile.cv && writing && (
        <NewCvForm onProfile={onProfile} onCancel={() => setWriting(false)} />
      )}

      {profile.documents.map((name) => (
        <div key={name} className="file">
          <p>{name}</p>
          <button
            type="button"
            className="quiet"
            disabled={locked}
            aria-label={`Ta bort ${name}`}
            onClick={() => attempt(async () => onProfile(await removeDocument(name)))}
          >
            Ta bort
          </button>
        </div>
      ))}
      <div className="file">
        <p className="muted">Gamla brev, diplom, intyg och betyg gör matchningen bättre.</p>
        <label className={locked ? "button second disabled" : "button second"}>
          Lägg till dokument
          <input
            type="file"
            accept=".pdf,.txt"
            multiple
            disabled={locked}
            onChange={(event) => upload(event, "document")}
          />
        </label>
      </div>

      {profile.cv && profile.has_new_files && !profile.proposal && (
        <div className="next">
          <p>Claude kan läsa dina nya filer och fylla i svar och meriter åt dig.</p>
          <button
            type="button"
            disabled={locked}
            onClick={() => attempt(async () => onTask(await startReading()))}
          >
            Läs mina filer
          </button>
        </div>
      )}
    </section>
  );
}
