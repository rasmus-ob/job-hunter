import { useId } from "react";
import { JOB_TYPES, type Question } from "../questions";

type Props = {
  question: Question;
  value: string;
  onChange: (value: string) => void;
  note?: string; // For example where the answer was found
};

/** One question with the kind of input that fits it. The answer is always a text. */
export function Field({ question, value, onChange, note }: Props) {
  const id = useId();
  const label = (
    <>
      {question.text}
      {question.optional && <span className="muted"> (frivilligt)</span>}
    </>
  );
  const help = [question.hint, note].filter(Boolean).join(" ");

  if (question.type === "yes-no" || question.type === "job-types") {
    const many = question.type === "job-types";
    const options = many
      ? JOB_TYPES
      : [
          { value: "ja", label: "Ja" },
          { value: "nej", label: "Nej" },
        ];
    const chosen = many ? readJobTypes(value) : [readYesNo(value)];
    const choose = (option: string, on: boolean) => {
      if (!many) return onChange(option);
      const next = options.filter((o) => (o.value === option ? on : chosen.includes(o.value)));
      onChange(next.map((o) => o.value).join(", "));
    };
    return (
      <fieldset className="field">
        <legend>{label}</legend>
        {help && <p className="muted">{help}</p>}
        <div className="options">
          {options.map((option) => (
            <label key={option.value} className="choose">
              <input
                type={many ? "checkbox" : "radio"}
                name={id}
                checked={chosen.includes(option.value)}
                onChange={(event) => choose(option.value, event.target.checked)}
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
    );
  }

  const shared = {
    id,
    value,
    "aria-describedby": help ? `${id}-help` : undefined,
  };
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {help && (
        <p className="muted" id={`${id}-help`}>
          {help}
        </p>
      )}
      {question.type === "long" ? (
        <textarea {...shared} rows={2} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <input
          {...shared}
          type={question.type ?? "text"}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </div>
  );
}

/** The answer as the student should see it. */
export function showAnswer(question: Question, value: string): string {
  if (!value.trim()) return "Inget svar";
  if (question.type === "yes-no") return readYesNo(value) === "ja" ? "Ja" : "Nej";
  if (question.type !== "job-types") return value;
  const chosen = readJobTypes(value);
  return JOB_TYPES.filter((type) => chosen.includes(type.value))
    .map((type) => type.label)
    .join(", ");
}

/** The terminal also accepts numbers and "alla". */
function readJobTypes(value: string): string[] {
  const all = JOB_TYPES.map((type) => type.value);
  if (value.trim().toLowerCase() === "alla") return all;
  return value
    .toLowerCase()
    .split(",")
    .map((item) => all[Number(item) - 1] ?? item.trim());
}

/** The terminal also accepts only the first letter. */
function readYesNo(value: string): string {
  const answer = value.toLowerCase();
  return { j: "ja", n: "nej" }[answer] ?? answer;
}
