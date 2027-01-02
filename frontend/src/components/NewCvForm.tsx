import { useState, type FormEvent } from "react";
import { createCv, type Profile } from "../api";
import { BACKGROUND_QUESTIONS, CONTACT_QUESTIONS, type Question } from "../questions";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { Field } from "./Field";

const JOB: Question = {
  text: "Vilket jobb eller vilken praktik har du haft?",
  hint: "Skriv vad, var och när, till exempel: Kassabiträde, Ica Maxi, juni-augusti 2025.",
  optional: true,
};
const DETAILS: Question = {
  text: "Vad gjorde du där, och vad är du nöjd med?",
  type: "long",
  optional: true,
};

type Props = { onProfile: (profile: Profile) => void; onCancel: () => void };

/** Questions that become a CV, for a student who has none. */
export function NewCvForm({ onProfile, onCancel }: Props) {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [jobs, setJobs] = useState([{ job: "", details: "" }]);
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);

  const fields = (questions: Record<string, Question>) =>
    Object.entries(questions).map(([name, question]) => (
      <Field
        key={name}
        question={question}
        value={answers[name] ?? ""}
        onChange={(value) => setAnswers((old) => ({ ...old, [name]: value }))}
      />
    ));
  const changeJob = (index: number, part: Partial<(typeof jobs)[number]>) =>
    setJobs((old) => old.map((job, i) => (i === index ? { ...job, ...part } : job)));

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    // The form disappears if it works, since there is a CV then
    await attempt(async () =>
      onProfile(await createCv({ answers, jobs: jobs.filter((job) => job.job.trim()) })),
    );
    setBusy(false);
  }

  return (
    <form className="form" onSubmit={submit}>
      <p>Ju mer konkret du svarar, desto bättre blir ditt CV.</p>
      {fields(CONTACT_QUESTIONS)}
      {jobs.map((job, index) => (
        <div key={index} className="form">
          <Field
            question={JOB}
            value={job.job}
            onChange={(value) => changeJob(index, { job: value })}
          />
          {job.job && (
            <Field
              question={DETAILS}
              value={job.details}
              onChange={(value) => changeJob(index, { details: value })}
            />
          )}
        </div>
      ))}
      <button
        type="button"
        className="second"
        onClick={() => setJobs([...jobs, { job: "", details: "" }])}
      >
        Lägg till ett jobb till
      </button>
      {fields(BACKGROUND_QUESTIONS)}
      <ErrorMessage text={error} />
      <div className="choices">
        <button type="submit" disabled={busy}>
          Gör mitt CV
        </button>
        <button type="button" className="quiet" onClick={onCancel}>
          Avbryt
        </button>
      </div>
    </form>
  );
}
