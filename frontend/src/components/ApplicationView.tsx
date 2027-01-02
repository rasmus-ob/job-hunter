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

  const detail = (label: string) =>
    application?.details.find((item) => item.label === label)?.value ?? "";
  const target = whereToApply(
    detail("Ansök via länk"),
    detail("Ansök via e-post"),
    detail("Annons"),
  );

  return (
    <div className="split">
      <section className="intro">
        <a href="#/ansokningar">Alla ansökningar</a>
        {application && (
          <>
            <h1>{application.title}</h1>
            <p>
              {application.employer}
              {detail("Sista ansökningsdag") && (
                <>
                  <br />
                  Sök senast {detail("Sista ansökningsdag")}
                </>
              )}
            </p>
            <ol className="steps">
              <li>
                <button type="button" className="second" onClick={copy}>
                  {copied ? "Kopierat" : "Kopiera brevet"}
                </button>
              </li>
              <li>
                <a className="button second" href={cvPdfUrl(id)} download>
                  Ladda ner CV
                </a>
              </li>
              {target && (
                <li>
                  <a className="button" href={target.href} target="_blank" rel="noreferrer">
                    {target.label}
                  </a>
                </li>
              )}
            </ol>
          </>
        )}
        <ErrorMessage text={error} />
      </section>

      {application && (
        <div className="parts">
          <section className="card">
            <h2>Brev</h2>
            <p className="muted">Ändra så att det låter som du. Det sparas av sig självt.</p>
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
            <p className="muted" role="status">
              {changed ? "Inte sparat än" : "Sparat"}
            </p>
          </section>

          <section className="card">
            <h2>CV</h2>
            <pre>{application.cv}</pre>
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
        </div>
      )}
    </div>
  );
}

function whereToApply(link: string, email: string, ad: string) {
  if (isWebAddress(link)) return { href: link, label: "Gå till ansökan" };
  if (isEmail(email)) return { href: `mailto:${email}`, label: "Mejla ansökan" };
  return isWebAddress(ad) ? { href: ad, label: "Öppna annonsen" } : null;
}

const isEmail = (text: string) => /^[^\s@]+@[^\s@]+$/.test(text);
const isWebAddress = (text: string) => /^https?:\/\/\S+$/.test(text);

/** Makes addresses possible to click. */
function Value({ text }: { text: string }) {
  if (isWebAddress(text)) {
    return (
      <a href={text} target="_blank" rel="noreferrer">
        {text}
      </a>
    );
  }
  if (isEmail(text)) return <a href={`mailto:${text}`}>{text}</a>;
  return text;
}
