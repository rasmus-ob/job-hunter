"""The addresses for jobs and applications."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints

from api.task import Task, TaskBusyError, TaskError, TaskRunner
from applicant.questions import all_questions
from core.ai import AiError
from core.profile import Profile
from flow import JobFlow, ProfileFlow
from job_searcher.municipalities import fetch_municipalities
from matching.rank import Match
from writing.company import find_company_facts
from writing.saved_applications import SavedApplication

router = APIRouter(prefix="/api")
tasks = TaskRunner()
flow = JobFlow()


class JobView(BaseModel):
    """What the website shows about a job."""

    id: str
    title: str
    employer: str
    municipality: str
    employment_type: str
    working_hours: str
    deadline: str
    description: str
    url: str
    status: str  # seen, chosen or rejected
    score: int
    reason: str
    merits: str
    missing: list[str]
    partly_missing: list[str]
    unclear: list[str]


class RejectBody(BaseModel):
    reason: str = Field("", max_length=500)


class ApplicationsBody(BaseModel):
    job_ids: list[str] = Field(min_length=1)


class LetterBody(BaseModel):
    letter: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)
    ]


class Detail(BaseModel):
    label: str
    value: str


class ApplicationSummary(BaseModel):
    id: str
    created: str
    title: str
    employer: str


class ApplicationView(ApplicationSummary):
    details: list[Detail]
    letter: str
    cv: str


@router.get("/task")
def get_task() -> Task:
    """Show what is running, or how the latest task ended."""
    return tasks.current


@router.post("/jobs/search", status_code=202)
def start_search() -> Task:
    """Search for new jobs and let Claude judge them, in the background."""
    return _start("search", _search)


@router.get("/jobs")
def get_jobs() -> list[JobView]:
    """Return the good jobs, best first."""
    flow.load()
    return [_job_view(m) for m in sorted(flow.matches, key=lambda m: m.score, reverse=True)]


@router.post("/jobs/{job_id}/reject")
def reject_job(job_id: str, body: RejectBody) -> JobView:
    """Remember that the student does not want the job, and why."""
    flow.load()
    match = _find_match(job_id)
    flow.reject(match.job, body.reason.strip())
    return _job_view(match)


@router.post("/applications", status_code=202)
def start_applications(body: ApplicationsBody) -> Task:
    """Write a CV and a letter for each chosen job, in the background."""
    flow.load()
    matches = [_find_match(job_id) for job_id in dict.fromkeys(body.job_ids)]
    return _start("applications", lambda task: _write(task, matches))


@router.get("/applications")
def get_applications() -> list[ApplicationSummary]:
    return [ApplicationSummary(**_summary(item)) for item in flow.applications()]


@router.get("/applications/{application_id}")
def get_application(application_id: str) -> ApplicationView:
    return _application_view(_find_application(application_id))


@router.put("/applications/{application_id}/letter")
def save_letter(application_id: str, body: LetterBody) -> ApplicationView:
    application = _find_application(application_id)
    application.save_letter(body.letter)
    return _application_view(application)


@router.get("/applications/{application_id}/cv.pdf")
def get_cv_pdf(application_id: str) -> FileResponse:
    application = _find_application(application_id)
    return FileResponse(application.cv_pdf, media_type="application/pdf", filename="cv.pdf")


def _search(task: Task) -> None:
    task.next_step("Läser profilen")
    municipalities = fetch_municipalities()
    profile = _load_profile(municipalities)

    task.next_step("Hämtar annonser")
    jobs = flow.search(profile, municipalities)
    suitable = flow.suitable_jobs(jobs, profile)
    flow.load()
    new = flow.new_jobs(suitable, profile)
    # Jobs that only the terminal has shown have no saved judgment to show here
    judged = {match.job.id for match in flow.matches}
    new += [job for job in flow.undecided_jobs(suitable) if job.id not in judged]
    task.messages.append(f"Hittade {len(jobs)} jobb. {len(new)} av dem är nya och går att söka.")
    if not new:
        return

    task.next_step("Claude bedömer jobben", len(new))
    matches, failed = flow.judge(new, profile, task.set_done)
    # They are saved, so the website can show them at any time
    flow.mark_seen(matches)
    task.messages.append(f"{len(matches)} nya jobb är värda att söka.")
    if failed:
        task.messages.append(f"{failed} jobb kunde inte bedömas. De provas igen nästa gång.")


def _write(task: Task, matches: list[Match]) -> None:
    task.next_step("Läser profilen")
    profile = _load_profile(fetch_municipalities())
    folder = flow.new_output_folder()

    task.next_step("Skriver ansökningar", len(matches))
    written = 0
    for number, match in enumerate(matches, start=1):
        task.step = f"Skriver ansökan: {match.job.title}"
        try:
            facts = find_company_facts(match.job)
        except AiError:
            facts = []  # The letter can be written without them
        try:
            flow.write_application(match, profile, facts, folder)
            written += 1
        except AiError as error:
            task.messages.append(f"{match.job.title}: {error}")
        task.set_done(number)

    if not written:
        raise TaskError("Ingen ansökan kunde skrivas.")
    task.messages.append(f"{written} av {len(matches)} ansökningar är klara.")


def _load_profile(municipalities: dict[str, str]) -> Profile:
    profile = ProfileFlow(all_questions(list(municipalities)))
    profile.load()
    if profile.saved.cv is None:
        raise TaskError("Det finns ingen profil än. Skapa den först.")
    profile.remove_unusable_answers()
    if missing := profile.missing_questions():
        labels = ", ".join(question.label for question in missing)
        raise TaskError(f"Profilen behöver nya svar på: {labels}.")
    return profile.build()


def _start(kind: str, work) -> Task:
    try:
        return tasks.start(kind, work)
    except TaskBusyError:
        raise HTTPException(409, "Något annat pågår redan. Vänta tills det är klart.") from None


def _find_match(job_id: str) -> Match:
    for match in flow.matches:
        if match.job.id == job_id:
            return match
    raise HTTPException(404, "Jobbet finns inte i listan.")


def _find_application(application_id: str) -> SavedApplication:
    # Looked up in the list, so an id can never point at another file on the computer
    for application in flow.applications():
        if application.id == application_id:
            return application
    raise HTTPException(404, "Ansökan finns inte.")


def _job_view(match: Match) -> JobView:
    job = match.job
    return JobView(
        id=job.id,
        title=job.title,
        employer=job.employer,
        municipality=job.municipality,
        employment_type=job.employment_type,
        working_hours=job.working_hours_type,
        deadline=job.application_deadline[:10],
        description=job.description,
        url=job.webpage_url,
        status=flow.status(job),
        score=match.score,
        reason=match.reason,
        merits=match.facts,
        missing=[item.text for item in match.gaps if item.met == "no"],
        partly_missing=[item.text for item in match.gaps if item.met == "partly"],
        unclear=[item.text for item in match.unclear],
    )


def _summary(application: SavedApplication) -> dict[str, str]:
    return {
        "id": application.id,
        "created": application.created,
        "title": application.title,
        "employer": application.employer,
    }


def _application_view(application: SavedApplication) -> ApplicationView:
    return ApplicationView(
        **_summary(application),
        details=[Detail(label=label, value=value) for label, value in application.details],
        letter=application.letter,
        cv=application.cv_text,
    )
