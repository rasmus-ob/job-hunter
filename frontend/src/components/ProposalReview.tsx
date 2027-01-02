import { useState, type FormEvent } from "react";
import { acceptProposal, type Profile } from "../api";
import { SEARCH_QUESTIONS } from "../questions";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { Field } from "./Field";
import { MeritEditor, toChanged, toEdited } from "./MeritEditor";

type Props = {
  proposal: NonNullable<Profile["proposal"]>;
  kinds: string[];
  onProfile: (profile: Profile) => void;
};

/** What Claude found in the files. Nothing is saved until the student has checked it. */
export function ProposalReview({ proposal, kinds, onProfile }: Props) {
  const [answers, setAnswers] = useState<Record<string, string>>(
    Object.fromEntries(proposal.answers.map(({ field, answer }) => [field, answer])),
  );
  const [merits, setMerits] = useState(() => toEdited(proposal.merits));
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);

  const found = proposal.answers.filter(({ field }) => field in answers);
  const skip = (field: string) => setAnswers(({ [field]: _skipped, ...others }) => others);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    await attempt(async () => onProfile(await acceptProposal(answers, toChanged(merits))));
    setBusy(false);
  }

  return (
    <form className="card proposal" onSubmit={submit}>
      <h2>Det här hittade Claude</h2>
      <p>Rätta det som är fel och ta bort det som inte stämmer. Sedan sparar du.</p>

      {found.length > 0 && <h3>Svar</h3>}
      {found.map(({ field, label, source, before }) => (
        <div key={field} className="found">
          <Field
            question={SEARCH_QUESTIONS[field] ?? { text: label }}
            value={answers[field]}
            note={`Från ${source}.` + (before === null ? "" : ` Tidigare: ${before || "inget"}.`)}
            onChange={(value) => setAnswers((old) => ({ ...old, [field]: value }))}
          />
          <button
            type="button"
            className="quiet"
            aria-label={`Ta bort svaret om ${label}`}
            onClick={() => skip(field)}
          >
            Ta bort
          </button>
        </div>
      ))}

      <h3>Meriter</h3>
      <MeritEditor merits={merits} kinds={kinds} onChange={setMerits} />

      <ErrorMessage text={error} />
      <button type="submit" disabled={busy}>
        Spara det här
      </button>
    </form>
  );
}
