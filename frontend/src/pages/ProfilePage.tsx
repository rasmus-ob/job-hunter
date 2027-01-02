import { useEffect, useState } from "react";
import { getProfile, type Profile, type Task } from "../api";
import { Answers } from "../components/Answers";
import { ErrorMessage } from "../components/ErrorMessage";
import { Files } from "../components/Files";
import { Merits } from "../components/Merits";
import { ProposalReview } from "../components/ProposalReview";
import { useAttempt } from "../useAttempt";

type Props = {
  running: boolean;
  onTask: (task: Task) => void;
  onChecked: () => void; // The student has checked what Claude found
};

export function ProfilePage({ running, onTask, onChecked }: Props) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, attempt] = useAttempt();

  // When the page opens, and every time the work in the background ends
  useEffect(() => {
    if (!running) void attempt(async () => setProfile(await getProfile()));
  }, [running, attempt]);

  return (
    <>
      <div className="title">
        <h1>Profil</h1>
        {profile?.ready && !profile.proposal && <a href="#/jobb">Profilen är klar. Sök jobb</a>}
      </div>
      <ErrorMessage text={error} />

      {profile && (
        <>
          <Files profile={profile} running={running} onProfile={setProfile} onTask={onTask} />
          {profile.proposal ? (
            // The rest waits, so that the student checks what Claude found first
            <ProposalReview
              proposal={profile.proposal}
              kinds={profile.merit_kinds}
              onProfile={(profile) => {
                setProfile(profile);
                onChecked();
              }}
            />
          ) : (
            <>
              <Answers profile={profile} onProfile={setProfile} />
              <Merits
                key={profile.merits.map((merit) => merit.kind + merit.text).join("|")}
                profile={profile}
                onProfile={setProfile}
              />
            </>
          )}
        </>
      )}
    </>
  );
}
