"""The addresses for the student's profile."""

from dataclasses import dataclass, field
from functools import cache
from pathlib import Path, PureWindowsPath
from threading import RLock
from typing import Annotated, Literal

import requests
from fastapi import APIRouter, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, StringConstraints

from api.task import Task, TaskError, start_task, tasks
from applicant.background import BACKGROUND_QUESTIONS, CONTACT_QUESTIONS
from applicant.cv import CvError
from applicant.find_answers import FoundAnswer
from applicant.merits import KINDS
from applicant.questions import Question, all_questions
from core.ai import AiError
from core.profile import BY_STUDENT, Merit, Profile
from flow import ProfileFlow
from job_searcher.municipalities import fetch_municipalities

MAX_FILE_SIZE = 10_000_000

router = APIRouter(prefix="/api/profile")

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5_000)]
RequiredText = Annotated[Text, StringConstraints(min_length=1)]


@dataclass
class Proposal:
    """What Claude found in the files, until the student has checked it."""

    answers: list[FoundAnswer] | None = None  # None = not read, so there is nothing to accept
    merits: list[Merit] | None = None
    name: str = ""


@dataclass
class State:
    proposal: Proposal | None = None
    # Every change reads, changes and saves the whole profile, so they have to take turns
    lock: RLock = field(default_factory=RLock)


state = State()


class AnswerView(BaseModel):
    field: str
    label: str
    answer: str | None  # None = the student has to answer


class FoundAnswerView(BaseModel):
    field: str
    label: str
    answer: str
    source: str
    before: str | None  # The saved answer that it would replace


class MeritView(BaseModel):
    kind: str
    text: str
    source: str
    certain: bool  # False if the text is not found word for word in the file


class ProposalView(BaseModel):
    answers: list[FoundAnswerView]
    merits: list[MeritView]


class ProfileView(BaseModel):
    cv: str | None  # File name
    documents: list[str]
    name: str
    answers: list[AnswerView]
    merits: list[MeritView]
    merit_kinds: list[str]
    has_new_files: bool  # True when Claude should read them
    proposal: ProposalView | None
    ready: bool  # True when it is possible to search for jobs
    messages: list[str] = []


class AnswerBody(BaseModel):
    answer: Text


class MeritBody(BaseModel):
    original: str | None = None  # The text it had before, None for a new merit
    kind: Literal[*KINDS]
    text: RequiredText


class AcceptBody(BaseModel):
    """Everything that is right. What is left out is rejected."""

    answers: dict[str, Text]  # By field
    merits: list[MeritBody]


class JobBody(BaseModel):
    job: RequiredText
    details: Text = ""


class NewCvBody(BaseModel):
    answers: dict[str, Text]  # By field, see CONTACT_QUESTIONS and BACKGROUND_QUESTIONS
    jobs: list[JobBody] = Field([], max_length=30)


@router.get("")
def get_profile() -> ProfileView:
    with state.lock:
        return _view(_open())


@router.post("/files")
def upload_file(
    file: UploadFile, kind: Annotated[Literal["cv", "document"], Form()]
) -> ProfileView:
    """Add a document, or replace the CV. Claude does not read it until /read."""
    name = _file_name(file.filename or "")
    data = file.file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(413, "Filen är för stor. Den får vara högst 10 MB.")

    with state.lock:
        flow = _open_for_files()
        try:
            messages = (
                flow.upload_cv(name, data) if kind == "cv" else flow.upload_document(name, data)
            )
        except CvError as error:
            raise HTTPException(422, str(error)) from error
        return _view_new_files(flow, messages)


@router.delete("/files/{name}")
def remove_file(name: str) -> ProfileView:
    """Stop using a document. Only the website's own copy is deleted."""
    with state.lock:
        flow = _open_for_files()
        # Only names that are in the profile, so that no other file can be deleted
        if name not in flow.saved.documents:
            raise HTTPException(404, "Dokumentet finns inte i profilen.")
        return _view_new_files(flow, flow.remove_document(name))


@router.post("/cv")
def create_cv(body: NewCvBody) -> ProfileView:
    """Make a CV from answers, for a student who has none."""
    answers = {}
    for question in CONTACT_QUESTIONS + BACKGROUND_QUESTIONS:
        answers[question.field] = body.answers.get(question.field, "")
        _check(question, answers[question.field])

    with state.lock:
        flow = _open_for_files()
        flow.set_cv(flow.create_cv(answers, [(job.job, job.details) for job in body.jobs]))
        return _view_new_files(flow, flow.update_files())


@router.post("/read", status_code=202)
def start_reading() -> Task:
    """Let Claude look for answers and merits in new files, in the background."""
    return start_task("read", _read)


@router.post("/accept")
def accept_proposal(body: AcceptBody) -> ProfileView:
    """Save what the student has checked. Changed texts are saved as the student wrote them."""
    with state.lock:
        proposal = state.proposal
        if not proposal:
            raise HTTPException(409, "Det finns inget att godkänna. Ladda om sidan.")
        flow = _open(known_municipalities() if "municipalities" in body.answers else [])
        for name, answer in body.answers.items():
            _check(_find_question(flow, name), answer)
        # Before anything is saved, since it may fail
        merits = _changed_merits(flow, proposal.merits or [], body.merits)

        if proposal.answers is not None:
            flow.accept_answers(body.answers)
        if proposal.merits is not None:
            flow.accept_merits(proposal.name, merits)
        state.proposal = None
        return _view(flow)


@router.put("/answers/{name}")
def save_answer(name: str, body: AnswerBody) -> ProfileView:
    with state.lock:
        flow = _open(known_municipalities() if name == "municipalities" else [])
        question = _find_question(flow, name)
        _check(question, body.answer)
        flow.set_answer(question, body.answer)
        return _view(flow)


@router.put("/merits")
def save_merits(body: list[MeritBody]) -> ProfileView:
    """Replace the whole list. Merits that are left out are never suggested again."""
    with state.lock:
        flow = _open()
        flow.set_merits(_changed_merits(flow, flow.saved.merits, body))
        return _view(flow)


def load_finished_profile(municipalities: dict[str, str]) -> Profile:
    """Return the profile to search with. Raises TaskError if something is missing."""
    with state.lock:
        flow = _open(list(municipalities))
        if flow.saved.cv is None:
            raise TaskError("Det finns inget CV än. Lägg till det i profilen först.")
        flow.remove_unusable_answers()
        if missing := flow.missing_questions():
            labels = ", ".join(question.label for question in missing)
            raise TaskError(f"Profilen behöver svar på: {labels}.")
        return flow.build()


@cache
def known_municipalities() -> list[str]:
    """Fetched once, since they are needed every time an answer is checked."""
    try:
        return list(fetch_municipalities())
    except requests.RequestException as error:
        raise HTTPException(502, "Kunde inte hämta kommunerna. Försök igen.") from error


def _read(task: Task) -> None:
    task.next_step("Läser filerna")
    municipalities = list(fetch_municipalities())
    with state.lock:
        flow = _open(municipalities)
        if flow.saved.cv is None:
            raise TaskError("Det finns inget CV än. Lägg till det först.")
        task.messages += flow.update_files()
        flow.remove_unusable_answers()
        if not flow.has_files_for_merits():
            flow.remove_old_merits()
    # The files cannot change while this runs, see _open_for_files

    proposal = Proposal()
    errors = []
    if flow.has_files_to_search():
        task.next_step("Claude letar efter svar i dina filer")
        try:
            proposal.answers = flow.find_answers()
        except AiError as error:
            errors.append(str(error))
    if flow.has_files_for_merits():
        task.next_step("Claude gör en lista över dina meriter")
        try:
            proposal.name, proposal.merits = flow.find_merits()
        except AiError as error:
            errors.append(str(error))

    if proposal.answers is None and proposal.merits is None:
        if errors:
            raise TaskError(errors[0])
        task.messages.append("Det finns inga nya filer att läsa.")
        return
    if errors:
        task.messages.append(f"Claude hann inte läsa allt. Läs filerna igen senare. {errors[0]}")
    if proposal.answers or proposal.merits:
        with state.lock:
            state.proposal = proposal
        task.messages.append("Kontrollera det som Claude hittade.")
        return

    # Nothing to check, so the files are finished
    with state.lock:
        flow = _open()
        if proposal.answers is not None:
            flow.accept_answers({})
        if proposal.merits is not None:
            flow.accept_merits(proposal.name, [])
    task.messages.append("Claude hittade inget nytt.")


def _open(municipalities: list[str] | None = None) -> ProfileFlow:
    """Load the saved profile. The municipalities are needed to check or read such an answer."""
    flow = ProfileFlow(all_questions(municipalities or []))
    flow.load()
    return flow


def _open_for_files() -> ProfileFlow:
    """Load the profile before its files change, which must not happen while Claude reads them."""
    if tasks.current.kind == "read" and tasks.current.state == "running":
        raise HTTPException(409, "Claude läser dina filer. Vänta tills det är klart.")
    return _open()


def _view_new_files(flow: ProfileFlow, messages: list[str]) -> ProfileView:
    """Show the profile after a change of files, and drop what Claude found in the old ones."""
    state.proposal = None
    return _view(flow, messages)


def _file_name(name: str) -> str:
    """Return a safe file name, without any folders."""
    name = PureWindowsPath(name).name.strip().lstrip(".")  # Handles both / and \
    if Path(name).suffix.lower() not in (".pdf", ".txt") or len(name.encode()) > 200:
        raise HTTPException(422, "Välj en .pdf- eller .txt-fil med ett kort namn.")
    return name


def _find_question(flow: ProfileFlow, name: str) -> Question:
    for question in flow.questions:
        if question.field == name:
            return question
    raise HTTPException(404, "Frågan finns inte.")


def _check(question: Question, answer: str) -> None:
    try:
        question.parse(answer)
    except ValueError as error:
        raise HTTPException(422, f"{question.label}: {error}") from error


def _changed_merits(flow: ProfileFlow, old: list[Merit], wanted: list[MeritBody]) -> list[Merit]:
    """Apply the student's changes. Wrong merits are remembered, as in the terminal."""
    left = {merit.text: merit for merit in old}
    pairs = []
    for item in wanted:
        merit = left.pop(item.original, None) if item.original is not None else None
        if item.original is not None and merit is None:
            raise HTTPException(409, "Meritlistan har ändrats. Ladda om sidan.")
        pairs.append((item, merit))

    merits = []
    for item, merit in pairs:
        if merit and item.text == merit.text:
            merits.append(Merit(item.kind, merit.text, merit.source, merit.quote))
            continue
        if merit:
            flow.correct_merit(merit, item.text)
        merits.append(Merit(item.kind, item.text, BY_STUDENT))
    for merit in left.values():
        flow.correct_merit(merit, "")
    return merits


def _view(flow: ProfileFlow, messages: list[str] | None = None) -> ProfileView:
    saved = flow.saved
    proposal = None
    if state.proposal:
        proposal = ProposalView(
            answers=[
                FoundAnswerView(
                    field=found.question.field,
                    label=found.question.label,
                    answer=found.text,
                    source=found.source,
                    before=saved.answers.get(found.question.field),
                )
                for found in state.proposal.answers or []
            ],
            merits=[_merit_view(merit) for merit in state.proposal.merits or []],
        )
    return ProfileView(
        cv=Path(saved.cv_path).name if saved.cv else None,
        documents=sorted(saved.documents),
        name=saved.name,
        answers=[
            AnswerView(field=q.field, label=q.label, answer=saved.answers.get(q.field))
            for q in flow.questions
        ],
        merits=[_merit_view(merit) for merit in saved.merits],
        merit_kinds=KINDS,
        has_new_files=flow.has_files_to_search() or flow.has_files_for_merits(),
        proposal=proposal,
        ready=saved.cv is not None and not flow.missing_questions(),
        messages=messages or [],
    )


def _merit_view(merit: Merit) -> MeritView:
    return MeritView(
        kind=merit.kind,
        text=merit.text,
        source=merit.source,
        certain=merit.source == BY_STUDENT or bool(merit.quote),
    )
