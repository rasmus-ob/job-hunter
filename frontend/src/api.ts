// The only file that talks to the backend. The types match backend/api/.

export type Job = {
  id: string;
  title: string;
  employer: string;
  municipality: string;
  employment_type: string;
  working_hours: string;
  deadline: string; // For example "2027-01-31", empty if it is not stated
  description: string;
  url: string;
  status: "seen" | "chosen" | "rejected";
  score: number;
  reason: string;
  merits: string;
  missing: string[];
  partly_missing: string[];
  unclear: string[];
};

export type Task = {
  kind: "none" | "read" | "search" | "applications";
  state: "idle" | "running" | "done" | "failed";
  step: string;
  done: number;
  total: number; // 0 = not known
  messages: string[];
  error: string;
};

const NO_CONTACT = "Får ingen kontakt med servern. Kontrollera att den är igång.";

export const getTask = () => request<Task>("GET", "/task");
export const getJobs = () => request<Job[]>("GET", "/jobs");
export const startSearch = () => request<Task>("POST", "/jobs/search");
export const rejectJob = (id: string, reason: string) =>
  request<Job>("POST", `/jobs/${encodeURIComponent(id)}/reject`, { reason });
export const startApplications = (jobIds: string[]) =>
  request<Task>("POST", "/applications", { job_ids: jobIds });

/** Send a request and return the answer. Throws an Error that can be shown to the user. */
async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  let answer: unknown;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    answer = await response.json();
  } catch {
    // Vite answers without JSON when Python is not running
    throw new Error(NO_CONTACT);
  }
  if (!response.ok) {
    const detail = (answer as { detail?: unknown }).detail;
    throw new Error(typeof detail === "string" ? detail : "Något gick fel. Försök igen.");
  }
  return answer as T;
}

/** Turn anything that was thrown into a text for the user. */
export const errorText = (error: unknown) =>
  error instanceof Error ? error.message : "Något gick fel. Försök igen.";
