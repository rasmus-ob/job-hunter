import { useState, type FormEvent } from "react";

const REASONS = ["För långt bort", "Fel tider", "Fel sorts jobb", "Kräver för mycket"];

type Props = { title: string; onReason: (reason: string) => void; onUndo: () => void };

/** Shown after a job is rejected. Nobody has to answer, but the next search learns from it. */
export function RejectReason({ title, onReason, onUndo }: Props) {
  const [writing, setWriting] = useState(false);
  const [reason, setReason] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (reason.trim()) onReason(reason);
  }

  return (
    <section className="why" aria-label={`Du nekade ${title}`}>
      <p>
        Varför inte <strong>{title}</strong>?
      </p>
      {writing ? (
        <form onSubmit={submit}>
          <input
            autoFocus
            aria-label="Din orsak"
            maxLength={500}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
          <button type="submit">Spara</button>
        </form>
      ) : (
        <div className="chips">
          <button type="button" className="undo" onClick={onUndo}>
            Ångra
          </button>
          {REASONS.map((text) => (
            <button key={text} type="button" onClick={() => onReason(text)}>
              {text}
            </button>
          ))}
          <button type="button" onClick={() => setWriting(true)}>
            Något annat
          </button>
        </div>
      )}
    </section>
  );
}
