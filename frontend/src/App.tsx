import { useCallback, useEffect, useRef, useState } from "react";
import { getTask, getWritings, isActive, type Task, type Writing } from "./api";
import { Celebration } from "./components/Celebration";
import { ErrorMessage } from "./components/ErrorMessage";
import { TaskStatus } from "./components/TaskStatus";
import { ApplicationsPage } from "./pages/ApplicationsPage";
import { JobsPage } from "./pages/JobsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { useAttempt } from "./useAttempt";

// The address decides the page, for example #/profil, so the browser's back button works
const PAGES = [
  { path: "jobb", label: "Jobb" },
  { path: "profil", label: "Profil" },
  { path: "ansokningar", label: "Ansökningar" },
];

export function App() {
  const [path, id] = useAddress();
  const [task, setTask] = useState<Task | null>(null);
  const [error, attempt] = useAttempt();
  const [writings, setWritings] = useState<Writing[]>([]);
  const [finished, setFinished] = useState<Writing | null>(null); // To celebrate
  const running = task?.state === "running";
  const writing = writings.filter(isActive).length;

  const refresh = useCallback(
    () =>
      attempt(async () => {
        const [task, writings] = await Promise.all([getTask(), getWritings()]);
        setTask(task);
        setWritings(writings);
      }),
    [attempt],
  );

  // Work may already be running when the page opens
  useEffect(() => {
    void refresh();
  }, [refresh]);

  // Celebrate only what was finished while the page was open
  const before = useRef<Writing[]>([]);
  useEffect(() => {
    const waited = new Set(before.current.filter(isActive).map((item) => item.job_id));
    const done = writings.find((item) => item.state === "done" && waited.has(item.job_id));
    if (done) setFinished(done);
    before.current = writings;
  }, [writings]);
  const stopParty = useCallback(() => setFinished(null), []);

  // Ask how far the work has come until it ends, and try again if there is no contact
  const waiting = running || writing > 0 || error !== "";
  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => void refresh(), 1000);
    return () => clearInterval(timer);
  }, [waiting, refresh]);

  return (
    <>
      <header>
        <strong>Job Hunter</strong>
        <nav aria-label="Sidor">
          {PAGES.map((page) => (
            <a
              key={page.path}
              href={`#/${page.path}`}
              aria-current={page.path === path ? "page" : undefined}
            >
              {page.label}
              {page.path === "ansokningar" && writing > 0 && (
                <span className="badge" role="img" aria-label={`${writing} skrivs nu`}>
                  {writing}
                </span>
              )}
            </a>
          ))}
        </nav>
      </header>

      <main>
        <ErrorMessage text={error} />
        {/* The page for jobs shows it next to the cards */}
        {task && path !== "jobb" && (running || (task.kind === "read" && path === "profil")) && (
          <TaskStatus task={task} />
        )}

        {/* Without contact at the start, the pages have nothing to show */}
        {task && path === "jobb" && (
          <JobsPage task={task} writings={writings} onTask={setTask} onWritings={setWritings} />
        )}
        {task && path === "profil" && (
          <ProfilePage
            running={running}
            onTask={setTask}
            // The message that asks the student to check is not needed any more
            onChecked={() => setTask({ ...task, state: "idle" })}
          />
        )}
        {task && path === "ansokningar" && <ApplicationsPage id={id} writings={writings} />}
      </main>

      {finished && (
        <Celebration
          key={finished.job_id}
          heading="CV och brev är klara"
          text={finished.title}
          link={{ href: "#/ansokningar", label: "Läs dem" }}
          onClose={stopParty}
        />
      )}
    </>
  );
}

/** Return the page and the id in the address, and follow when it changes. */
function useAddress(): [string, string] {
  const [hash, setHash] = useState(location.hash);

  useEffect(() => {
    const update = () => {
      setHash(location.hash);
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);

  const [, path = "", id = ""] = hash.split("/");
  return [PAGES.some((page) => page.path === path) ? path : "jobb", id];
}
