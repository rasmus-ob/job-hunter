import { useEffect, useRef, useState } from "react";
import { cvPdfUrl, getApplication, saveLetter, type Application } from "../api";
import { useAttempt } from "../useAttempt";
import { ErrorMessage } from "./ErrorMessage";

/** One application: the letter, the CV and where to send them. */
export function ApplicationView({ id }: { id: string }) {
  const [application, setApplication] = useState<Application | null>(null);
  const [letter, setLetter] = useState("");
  const [copied, setCopied] = useState(false);
  const [error, attempt] = useAttempt();

  useEffect(() => {
    void attempt(async () => {
      const application = await getApplication(id);
      setApplication(application);
      setLetter(application.letter);
    });
  }, [id, attempt]);

  const changed = application !== null && letter.trim() !== application.letter;

  // The browser's back button leaves the page without leaving the box first
  const unsaved = useRef<string | null>(null);
  unsaved.current = changed ? letter : null;
  useEffect(
    () => () => {
      if (unsaved.current?.trim()) void saveLetter(id, unsaved.current).catch(() => {});
    },
    [id],
  );

  async function save() {
    if (changed) await attempt(async () => setApplication(await saveLetter(id, letter)));
  }

  const copy = () =>
    attempt(async () => {
      try {
        await navigator.clipboard.writeText(letter);
      } catch {
        throw new Error("Kunde inte kopiera. Markera texten och kopiera den själv.");
      }
      setCopied(true);
    });

  return (
    <>
      <a href="#/ansokningar">Alla ansökningar</a>
      <ErrorMessage text={error} />
      {application && (
        <>
          <div className="title">
            <h1>{application.title}</h1>
          </div>

          <section className="card">
            <h2>Brev</h2>
            <p className="muted">
              Läs igenom och ändra så att det låter som du. Ändringar sparas när du lämnar rutan.
            </p>
            <textarea
              className="letter"
              aria-label="Brev"
              value={letter}
              onBlur={save}
              onChange={(event) => {
                setLetter(event.target.value);
                setCopied(false);
              }}
            />
            <div className="choices">
              <button type="button" onClick={copy}>
                Kopiera brevet
              </button>
              <p className="muted" role="status">
                {changed ? "Inte sparat än" : copied ? "Kopierat" : "Sparat"}
              </p>
            </div>
          </section>

          <section className="card">
            <h2>CV</h2>
            <pre>{application.cv}</pre>
            <a className="button" href={cvPdfUrl(id)} download>
              Ladda ner som PDF
            </a>
          </section>

          <section className="card">
            <h2>Om jobbet</h2>
            <dl>
              {application.details.map(({ label, value }, index) => (
                <div key={index}>
                  <dt>{label}</dt>
                  <dd>
                    <Value text={value} />
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        </>
      )}
    </>
  );
}

/** Makes addresses possible to click. */
function Value({ text }: { text: string }) {
  if (/^https?:\/\/\S+$/.test(text)) {
    return (
      <a href={text} target="_blank" rel="noreferrer">
        {text}
      </a>
    );
  }
  if (/^[^\s@]+@[^\s@]+$/.test(text)) return <a href={`mailto:${text}`}>{text}</a>;
  return text;
}
