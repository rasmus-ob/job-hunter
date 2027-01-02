import type { Profile } from "../api";
import { MatchScore } from "./MatchScore";

/** How much of the profile is filled in, and what to do next. */
export function ProfileProgress({ profile }: { profile: Profile }) {
  const missing = profile.answers.filter(({ answer }) => answer === null).length;
  // The CV counts as much as one answer
  const total = profile.answers.length + 1;
  const done = total - missing - (profile.cv ? 0 : 1);
  const percent = Math.round((done / total) * 100);
  const firstName = profile.name.split(" ")[0];

  return (
    <section className={percent === 100 ? "intro great" : "intro"}>
      <h1>{firstName ? `Hej ${firstName}!` : "Berätta om dig"}</h1>
      <div className="progress">
        <MatchScore score={percent} label={`Profilen är klar till ${percent} procent`} />
        <div>
          <p>{nextStep(profile, missing)}</p>
          {profile.ready && !profile.proposal && (
            <a className="button" href="#/jobb">
              Hitta jobb
            </a>
          )}
        </div>
      </div>
    </section>
  );
}

function nextStep(profile: Profile, missing: number) {
  if (!profile.cv) return "Börja med ditt CV, så fyller Claude i resten så långt det går.";
  if (profile.proposal) return "Kolla att det Claude hittade stämmer.";
  if (missing > 0) return missing === 1 ? "Bara en fråga kvar." : `${missing} frågor kvar.`;
  return "Allt är klart. Ju fler meriter, desto bättre matchningar.";
}
