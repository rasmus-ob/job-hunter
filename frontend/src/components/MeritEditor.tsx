import type { ChangedMerit, Merit } from "../api";

/** A merit that is being edited. The key follows it when others are removed. */
export type EditedMerit = ChangedMerit & { key: number; source: string; certain: boolean };

let nextKey = 0;

export const toEdited = (merits: Merit[]): EditedMerit[] =>
  merits.map((merit) => ({ ...merit, original: merit.text, key: nextKey++ }));

/** Empty rows are the same as removed ones. */
export const toChanged = (merits: EditedMerit[]): ChangedMerit[] =>
  merits
    .filter((merit) => merit.text.trim())
    .map(({ original, kind, text }) => ({ original, kind, text: text.trim() }));

type Props = {
  merits: EditedMerit[];
  kinds: string[];
  onChange: (merits: EditedMerit[]) => void;
};

export function MeritEditor({ merits, kinds, onChange }: Props) {
  const change = (key: number, part: Partial<EditedMerit>) =>
    onChange(merits.map((merit) => (merit.key === key ? { ...merit, ...part } : merit)));
  const add = () =>
    onChange([
      ...merits,
      { key: nextKey++, original: null, kind: "Övrigt", text: "", source: "du", certain: true },
    ]);

  return (
    <>
      <ul className="merits">
        {merits.map((merit) => (
          <li key={merit.key}>
            <select
              aria-label="Typ av merit"
              value={merit.kind}
              onChange={(event) => change(merit.key, { kind: event.target.value })}
            >
              {kinds.map((kind) => (
                <option key={kind}>{kind}</option>
              ))}
            </select>
            <textarea
              aria-label="Merit"
              rows={2}
              value={merit.text}
              autoFocus={merit.original === null && !merit.text}
              onChange={(event) => change(merit.key, { text: event.target.value })}
            />
            <button
              type="button"
              className="quiet"
              aria-label={`Ta bort ${merit.text || "tom merit"}`}
              onClick={() => onChange(merits.filter(({ key }) => key !== merit.key))}
            >
              Ta bort
            </button>
            <p className="muted">
              {merit.source === "du" ? "Du har skrivit det här." : `Från ${merit.source}.`}
              {!merit.certain && " Står inte ordagrant i filen. Stämmer det?"}
            </p>
          </li>
        ))}
      </ul>
      <button type="button" className="second" onClick={add}>
        Lägg till en merit
      </button>
    </>
  );
}
