import { useEffect, useRef, useState, type FormEvent } from "react";
import { saveAnswer, type Answer, type Profile } from "../api";
import { SEARCH_QUESTIONS } from "../questions";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";
import { Field, showAnswer } from "./Field";

type Props = { profile: Profile; onProfile: (profile: Profile) => void };

const questionFor = ({ field, label }: Answer) => SEARCH_QUESTIONS[field] ?? { text: label };

/** The questions about the search: one card at a time for the new ones, and tiles to change. */
export function Answers({ profile, onProfile }: Props) {
  const missing = profile.answers.filter(({ answer }) => answer === null);
  const answered = profile.answers.filter(({ answer }) => answer !== null);
  const [started, setStarted] = useState(false);

  return (
    <>
      {missing.length > 0 && (
        <QuestionCard
          key={missing[0].field}
          answer={missing[0]}
          left={missing.length}
          focus={started}
          onSaved={(profile) => {
            setStarted(true);
            onProfile(profile);
          }}
        />
      )}
      {answered.length > 0 && (
        <section className="group">
          <h2>Det du söker</h2>
          <ul className="tiles">
            {answered.map((answer) => (
              <AnswerTile key={answer.field} answer={answer} onProfile={onProfile} />
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

type CardProps = {
  answer: Answer;
  left: number;
  focus: boolean; // Only after the first card, so that the page does not jump when it opens
  onSaved: (profile: Profile) => void;
};

function QuestionCard({ answer, left, focus, onSaved }: CardProps) {
  const question = questionFor(answer);
  const [value, setValue] = useState("");
  const { error, busy, save } = useSave(answer.field, onSaved);
  const form = useRef<HTMLFormElement>(null);

  useEffect(() => {
    if (focus) form.current?.querySelector<HTMLElement>("input, textarea")?.focus();
  }, [focus]);

  function submit(event: FormEvent) {
    event.preventDefault();
    void save(value);
  }

  return (
    <form ref={form} className={left > 1 ? "question more" : "question"} onSubmit={submit}>
      <p>{left === 1 ? "Sista frågan" : `${left} frågor kvar`}</p>
      <Field question={question} value={value} onChange={setValue} />
      <ErrorMessage text={error} />
      <div className="choices">
        <button type="submit" disabled={busy || !value.trim()}>
          {left === 1 ? "Klar" : "Nästa"}
        </button>
        {question.optional && (
          <button type="button" className="quiet" disabled={busy} onClick={() => save("")}>
            Hoppa över
          </button>
        )}
      </div>
    </form>
  );
}

/** A saved answer. It opens when it is pressed. */
function AnswerTile({ answer, onProfile }: { answer: Answer } & Pick<Props, "onProfile">) {
  const question = questionFor(answer);
  const saved = answer.answer ?? "";
  const [value, setValue] = useState<string | null>(null); // null = not open
  const { error, busy, save } = useSave(answer.field, (profile) => {
    setValue(null);
    onProfile(profile);
  });

  if (value === null) {
    return (
      <li>
        <button type="button" className="tile" onClick={() => setValue(saved)}>
          <span>{answer.label}</span>
          <strong>{showAnswer(question, saved)}</strong>
        </button>
      </li>
    );
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void save(value ?? "");
  }

  return (
    <li className="open">
      <form className="card" onSubmit={submit}>
        <Field question={question} value={value} onChange={setValue} />
        <ErrorMessage text={error} />
        <div className="choices">
          <button type="submit" disabled={busy || value === saved}>
            Spara
          </button>
          <button type="button" className="quiet" onClick={() => setValue(null)}>
            Avbryt
          </button>
        </div>
      </form>
    </li>
  );
}

function useSave(field: string, onSaved: (profile: Profile) => void) {
  const [error, attempt] = useAttempt();
  const [busy, setBusy] = useState(false);

  async function save(value: string) {
    setBusy(true);
    await attempt(async () => onSaved(await saveAnswer(field, value)));
    setBusy(false);
  }

  return { error, busy, save };
}
