import { useCallback, useEffect, useState } from "react";
import { getProfile, type Profile, type Task } from "../api";
import { Answers } from "../components/Answers";
import { Celebration } from "../components/Celebration";
import { ErrorMessage } from "../components/ErrorMessage";
import { Files } from "../components/Files";
import { Merits } from "../components/Merits";
import { ProfileProgress } from "../components/ProfileProgress";
import { ProposalReview } from "../components/ProposalReview";
import { useAttempt } from "../useAttempt";

type Props = {
  running: boolean;
  onTask: (task: Task) => void;
  onChecked: () => void; // The student has checked what Claude found
};

export function ProfilePage({ running, onTask, onChecked }: Props) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [party, setParty] = useState(false);
  const [error, attempt] = useAttempt();
  const stopParty = useCallback(() => setParty(false), []);

  // When the page opens, and every time the work in the background ends
  useEffect(() => {
    if (!running) void attempt(async () => setProfile(await getProfile()));
  }, [running, attempt]);

  if (!profile) return <ErrorMessage text={error} />;

  function update(changed: Profile) {
    setProfile(changed);
    if (changed.ready && !profile?.ready) setParty(true);
  }

  return (
    <div className="split">
      <ProfileProgress profile={profile} />

      <div className="parts">
        <ErrorMessage text={error} />
        {profile.messages.map((message) => (
          <p key={message} className="status">
            {message}
          </p>
        ))}
        <Files profile={profile} running={running} onProfile={update} onTask={onTask} />
        {profile.proposal ? (
          // The rest waits, so that the student checks what Claude found first
          <ProposalReview
            proposal={profile.proposal}
            kinds={profile.merit_kinds}
            onProfile={(profile) => {
              update(profile);
              onChecked();
            }}
          />
        ) : (
          <>
            <Answers profile={profile} onProfile={update} />
            <Merits
              key={profile.merits.map((merit) => merit.kind + merit.text).join("|")}
              profile={profile}
              onProfile={update}
            />
          </>
        )}
      </div>

      {party && (
        <Celebration
          heading="Din profil är klar"
          text="Nu kan Claude hitta jobb åt dig"
          link={{ href: "#/jobb", label: "Hitta jobb" }}
          onClose={stopParty}
        />
      )}
    </div>
  );
}
