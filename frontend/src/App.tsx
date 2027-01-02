import { useEffect, useState } from "react";
import { getTask, type Task } from "./api";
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

// Where the result of finished work is shown
const RESULT_PAGE: Record<Task["kind"], string> = {
  none: "",
  read: "profil",
  search: "jobb",
  applications: "jobb",
};

export function App() {
  const [path, id] = useAddress();
  const [task, setTask] = useState<Task | null>(null);
  const [error, attempt] = useAttempt();
  const running = task?.state === "running";

  // Work may already be running when the page opens
  useEffect(() => {
    void attempt(async () => setTask(await getTask()));
  }, [attempt]);

  // Ask how far the work has come until it ends, and try again if there is no contact
  const waiting = running || error !== "";
  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => {
      void attempt(async () => setTask(await getTask()));
    }, 1000);
    return () => clearInterval(timer);
  }, [waiting, attempt]);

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
            </a>
          ))}
        </nav>
      </header>

      <main>
        <ErrorMessage text={error} />
        {task && (running || RESULT_PAGE[task.kind] === path) && <TaskStatus task={task} />}

        {/* Without contact at the start, the pages have nothing to show */}
        {task && path === "jobb" && <JobsPage running={running} onTask={setTask} />}
        {task && path === "profil" && (
          <ProfilePage
            running={running}
            onTask={setTask}
            // The message that asks the student to check is not needed any more
            onChecked={() => setTask({ ...task, state: "idle" })}
          />
        )}
        {task && path === "ansokningar" && <ApplicationsPage id={id} running={running} />}
      </main>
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
