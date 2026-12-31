import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from core.models.job import Job
from core.profile import RejectedJob

SEEN = "seen"  # Shown, but neither chosen nor rejected
CHOSEN = "chosen"  # Has an application
REJECTED = "rejected"  # The student does not want it
UNFIT = "unfit"  # Judged but not good enough to show

# How many earlier choices the AI gets to see
MAX_CHOSEN = 20
MAX_REJECTED = 30


class MemoryFileError(Exception):
    """The remembered jobs could not be read."""


@dataclass
class RememberedJob:
    title: str
    employer: str
    url: str
    deadline: str
    status: str
    reason: str = ""  # Why the student rejected it
    fingerprint: str = ""  # What an unfit job was judged against


class JobMemory:
    """The jobs from earlier runs, so that the student only sees new ones."""

    def __init__(self, path: Path):
        self.path = path
        self.jobs: dict[str, RememberedJob] = {}  # By job id, the latest last

    def load(self, today: date) -> None:
        """Read the saved jobs. A damaged file is kept, and MemoryFileError is raised."""
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            jobs = {job_id: RememberedJob(**item) for job_id, item in data.items()}
        except (ValueError, TypeError, AttributeError) as error:
            damaged = self.path.with_name("jobs_damaged.json")
            self.path.replace(damaged)
            raise MemoryFileError(
                f"Minnet av tidigare jobb gick inte att läsa. Det finns kvar som {damaged}."
            ) from error

        # Ads that have closed never come back, but the student's choices say something
        self.jobs = {
            job_id: job
            for job_id, job in jobs.items()
            if job.status in (CHOSEN, REJECTED)
            or not job.deadline
            or job.deadline[:10] >= today.isoformat()
        }

    def save(self) -> None:
        """Write to a new file first, so that an interruption never leaves half a file."""
        self.path.parent.mkdir(exist_ok=True)
        new = self.path.with_suffix(".tmp")
        data = {job_id: asdict(job) for job_id, job in self.jobs.items()}
        new.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        new.replace(self.path)

    def remember(self, job: Job, status: str, reason: str = "", fingerprint: str = "") -> None:
        self.jobs.pop(job.id, None)
        self.jobs[job.id] = RememberedJob(
            title=job.title,
            employer=job.employer,
            url=job.webpage_url,
            deadline=job.application_deadline,
            status=status,
            reason=reason,
            fingerprint=fingerprint,
        )

    def new_jobs(self, jobs: list[Job], fingerprint: str) -> list[Job]:
        """Return the jobs to judge. Unfit jobs come back when the fingerprint has changed."""
        return [
            job
            for job in jobs
            if job.id not in self.jobs
            or (
                self.jobs[job.id].status == UNFIT
                and self.jobs[job.id].fingerprint != fingerprint
            )
        ]

    def undecided(self, jobs: list[Job]) -> list[Job]:
        """Return the jobs that the student has seen without choosing or rejecting them."""
        return [job for job in jobs if job.id in self.jobs and self.jobs[job.id].status == SEEN]

    def chosen_titles(self) -> list[str]:
        titles = [job.title for job in self.jobs.values() if job.status == CHOSEN]
        return titles[-MAX_CHOSEN:]

    def rejected_jobs(self) -> list[RejectedJob]:
        """Return the rejected jobs that have a reason. Without one there is nothing to learn."""
        rejected = [
            RejectedJob(job.title, job.reason)
            for job in self.jobs.values()
            if job.status == REJECTED and job.reason
        ]
        return rejected[-MAX_REJECTED:]
