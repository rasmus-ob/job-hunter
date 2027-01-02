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

export type Merit = {
  kind: string;
  text: string;
  source: string; // "CV", a file name, or "du" when the student wrote it
  certain: boolean; // false if the text is not found word for word in the file
};

export type Answer = {
  field: string;
  label: string;
  answer: string | null; // null = the student has to answer
};

export type FoundAnswer = {
  field: string;
  label: string;
  answer: string;
  source: string;
  before: string | null; // The saved answer that it would replace
};

export type Profile = {
  cv: string | null;
  documents: string[];
  name: string;
  answers: Answer[];
  merits: Merit[];
  merit_kinds: string[];
  has_new_files: boolean;
  proposal: { answers: FoundAnswer[]; merits: Merit[] } | null;
  ready: boolean;
  messages: string[];
};

/** A merit as the student wants it. original is the text it had before, null for a new one. */
export type ChangedMerit = { original: string | null; kind: string; text: string };

export type NewCv = {
  answers: Record<string, string>;
  jobs: { job: string; details: string }[];
};

export type ApplicationSummary = {
  id: string;
  created: string; // For example "2027-01-02_103109"
  title: string;
  employer: string;
};

export type Application = ApplicationSummary & {
  details: { label: string; value: string }[];
  letter: string;
  cv: string;
};

const NO_CONTACT = "Får ingen kontakt med servern. Kontrollera att den är igång.";

export const getTask = () => request<Task>("GET", "/task");
export const getJobs = () => request<Job[]>("GET", "/jobs");
export const startSearch = () => request<Task>("POST", "/jobs/search");
export const rejectJob = (id: string, reason: string) =>
  request<Job>("POST", `/jobs/${encodeURIComponent(id)}/reject`, { reason });
export const startApplications = (jobIds: string[]) =>
  request<Task>("POST", "/applications", { job_ids: jobIds });


export const getProfile = () => request<Profile>("GET", "/profile");
export const removeDocument = (name: string) =>
  request<Profile>("DELETE", `/profile/files/${encodeURIComponent(name)}`);
export const createCv = (cv: NewCv) => request<Profile>("POST", "/profile/cv", cv);
export const startReading = () => request<Task>("POST", "/profile/read");
export const acceptProposal = (answers: Record<string, string>, merits: ChangedMerit[]) =>
  request<Profile>("POST", "/profile/accept", { answers, merits });
export const saveAnswer = (field: string, answer: string) =>
  request<Profile>("PUT", `/profile/answers/${field}`, { answer });
export const saveMerits = (merits: ChangedMerit[]) =>
  request<Profile>("PUT", "/profile/merits", merits);

export function uploadFile(file: File, kind: "cv" | "document") {
  const form = new FormData();
  form.append("file", file);
  form.append("kind", kind);
  return request<Profile>("POST", "/profile/files", form);
}

export const getApplications = () => request<ApplicationSummary[]>("GET", "/applications");
export const getApplication = (id: string) => request<Application>("GET", applicationPath(id));
export const saveLetter = (id: string, letter: string) =>
  request<Application>("PUT", `${applicationPath(id)}/letter`, { letter });
export const cvPdfUrl = (id: string) => `/api${applicationPath(id)}/cv.pdf`;

const applicationPath = (id: string) => `/applications/${encodeURIComponent(id)}`;

/** Send a request and return the answer. Throws an Error that can be shown to the user. */
async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const isFile = body instanceof FormData; // The browser adds the right headers for files
  let response: Response;
  let answer: unknown;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body && !isFile ? { "Content-Type": "application/json" } : undefined,
      body: isFile ? body : body ? JSON.stringify(body) : undefined,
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
