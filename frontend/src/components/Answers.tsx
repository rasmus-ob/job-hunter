import { useState, type FormEvent } from "react";
import { saveAnswer, type Profile } from "../api";
import { SEARCH_QUESTIONS } from "../questions";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { Field } from "./Field";

type Props = { profile: Profile; onProfile: (profile: Profile) => void };

/** The questions about the search. */
export function Answers({ profile, onProfile }: Props) {
  // Only what has been changed, so that nothing is lost when other parts of the profile change
  const [changes, setChanges] = useState<Record<string, string>>({});
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);

  const missing = profile.answers.filter(({ answer }) => answer === null);
  // An optional question that is left empty is also an answer
  const skipped = missing.filter(({ field }) => SEARCH_QUESTIONS[field]?.optional);
  const toSave = { ...Object.fromEntries(skipped.map(({ field }) => [field, ""])), ...changes };

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    const worked = await attempt(async () => {
      for (const [field, answer] of Object.entries(toSave)) {
        onProfile(await saveAnswer(field, answer));
        setChanges(({ [field]: _done, ...others }) => others);
      }
    });
    setSaved(worked);
    setBusy(false);
  }

  const unanswered = missing.filter(({ field }) => !(field in toSave)).length;
  return (
    <form className="card" onSubmit={submit}>
      <h2>Det du söker</h2>
      {unanswered > 0 && <p className="muted">Frågor som saknar svar: {unanswered}</p>}
      {profile.answers.map(({ field, label, answer }) => (
        <Field
          key={field}
          question={SEARCH_QUESTIONS[field] ?? { text: label }}
          value={changes[field] ?? answer ?? ""}
          onChange={(value) => {
            setSaved(false);
            setChanges((old) => ({ ...old, [field]: value }));
          }}
        />
      ))}
      <ErrorMessage text={error} />
      <div className="choices">
        <button type="submit" disabled={busy || Object.keys(toSave).length === 0}>
          Spara svaren
        </button>
        {saved && <p role="status">Sparat</p>}
      </div>
    </form>
  );
}
