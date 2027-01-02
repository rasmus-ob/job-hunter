import type { Task } from "../api";

/** Shows how far the work in the background has come, or how it ended. */
export function TaskStatus({ task }: { task: Task }) {
  if (task.state === "idle") return null;

  if (task.state === "running") {
    return (
      <section className="status" aria-live="polite">
        <p>
          <strong>{task.step}</strong>
          {task.total > 0 && ` ${task.done} av ${task.total} klara`}
        </p>
        {/* Without a value the bar only shows that something is happening */}
        <progress
          aria-label={task.step}
          value={task.total > 0 ? task.done : undefined}
          max={task.total || undefined}
        />
      </section>
    );
  }

  return (
    <section className={`status ${task.state}`} aria-live="polite">
      {task.error && <p>{task.error}</p>}
      {task.messages.map((message, index) => (
        <p key={index}>{message}</p>
      ))}
      {task.kind === "applications" && task.state === "done" && (
        <p>
          Filerna finns i mappen <code>backend/output</code>. Läs igenom dem innan du skickar dem.
        </p>
      )}
    </section>
  );
}
