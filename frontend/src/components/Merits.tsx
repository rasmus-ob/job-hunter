import { useState, type FormEvent } from "react";
import { saveMerits, type Profile } from "../api";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { MeritEditor, toChanged, toEdited } from "./MeritEditor";

type Props = { profile: Profile; onProfile: (profile: Profile) => void };

/** The saved list of merits. The parent gives it a new key when the saved list changes. */
export function Merits({ profile, onProfile }: Props) {
  const [merits, setMerits] = useState(() => toEdited(profile.merits));
  const [changed, setChanged] = useState(false);
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    await attempt(async () => {
      const profile = await saveMerits(toChanged(merits));
      setMerits(toEdited(profile.merits));
      setChanged(false);
      onProfile(profile);
    });
    setBusy(false);
  }

  return (
    <form className="group" onSubmit={submit}>
      <h2>Dina meriter</h2>
      <p className="muted">
        Claude använder bara det som står här när jobb bedöms och brev skrivs.
      </p>
      <MeritEditor
        merits={merits}
        kinds={profile.merit_kinds}
        onChange={(merits) => {
          setMerits(merits);
          setChanged(true);
        }}
      />
      <ErrorMessage text={error} />
      <div className="choices">
        <button type="submit" disabled={busy || !changed}>
          Spara meriterna
        </button>
        {changed && <p className="muted">Du har ändringar som inte är sparade.</p>}
      </div>
    </form>
  );
}
