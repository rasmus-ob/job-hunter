"""The steps of the program, shared by the terminal and the website.

Nothing here talks to the user. Whoever calls a step shows the result and asks the questions.
"""

import shutil
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from threading import RLock

from applicant.background import build_cv_text, save_cv_text
from applicant.cv import CvError, read_cv
from applicant.find_answers import FoundAnswer, find_answers
from applicant.merits import find_merits
from applicant.questions import Question
from applicant.saved_profile import (
    SavedFile,
    SavedProfile,
    build_profile,
    load_profile,
    remove_unusable_answers,
    save_profile,
    update_files,
    valid_merits,
)
from core.models.job import Job
from core.profile import BY_STUDENT, Merit, Profile
from job_searcher.job_searcher import JobSearcher
from matching.job_memory import CHOSEN, REJECTED, SEEN, UNFIT, JobMemory
from matching.match import filter_jobs
from matching.rank import Match, find_good_jobs, fingerprint
from matching.saved_matches import load_matches, save_matches
from writing.company import CompanyFact
from writing.save import save_application
from writing.saved_applications import SavedApplication, list_applications
from writing.write import write_application

# Personal data, ignored by git
OUTPUT = Path(__file__).parent / "output"
CV_FOLDER = Path(__file__).parent / "cv"
UPLOADS = CV_FOLDER / "uploads"  # Copies made by the website, never the student's own files
PROFILE_FILE = Path(__file__).parent / "saved" / "profile.json"
JOBS_FILE = PROFILE_FILE.with_name("jobs.json")
MATCHES_FILE = PROFILE_FILE.with_name("matches.json")


class ProfileFlow:
    """Builds the student's profile from files and answers, and saves every change."""

    def __init__(self, questions: list[Question]):
        self.questions = questions
        self.path = PROFILE_FILE
        self.saved = SavedProfile()

    def load(self) -> None:
        """Read the saved profile. If it is damaged, ProfileError is raised and it stays empty."""
        self.saved = load_profile(self.path)

    def save(self) -> None:
        save_profile(self.saved, self.path)

    def build(self) -> Profile:
        """Return the finished profile. Every question must have an answer."""
        return build_profile(self.saved, self.questions)

    # Files

    def set_cv(self, path: Path) -> None:
        self.saved.cv_path = str(path)

    def set_folder(self, path: Path | None) -> None:
        """Choose the folder with other documents. None means that there are none."""
        self.saved.folder = str(path) if path else ""
        self.saved.documents, self.saved.skipped = {}, {}

    def create_cv(self, answers: dict[str, str], jobs: list[tuple[str, str]]) -> Path:
        """Save answers about the student's background as a CV, and return the new file."""
        return save_cv_text(build_cv_text(answers, jobs), CV_FOLDER).resolve()

    def upload_cv(self, name: str, data: bytes) -> list[str]:
        """Save a copy of the CV and use it instead of the old one. Raises CvError."""
        new = self._save_upload(name, data)
        folder = UPLOADS / "cv"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        self.set_cv(new.replace(folder / name).resolve())
        return self.update_files()

    def upload_document(self, name: str, data: bytes) -> list[str]:
        """Save a copy of a document. One with the same name is replaced. Raises CvError."""
        new = self._save_upload(name, data)
        new.replace(self._own_documents() / name)
        return self.update_files()

    def remove_document(self, name: str) -> list[str]:
        """Stop using a document, and remove the merits that only stand there."""
        (self._own_documents() / name).unlink(missing_ok=True)
        messages = self.update_files()
        self.remove_old_merits()
        return messages

    def _save_upload(self, name: str, data: bytes) -> Path:
        """Save the file on its own first, so that one that cannot be read replaces nothing."""
        folder = UPLOADS / "new"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        file = folder / name
        file.write_bytes(data)
        try:
            read_cv(str(file))
        except CvError as error:
            file.unlink()
            raise CvError(str(error).replace(str(file), name)) from error
        return file

    def _own_documents(self) -> Path:
        """Return the website's folder for documents.

        If the student chose another folder in the terminal, its documents are copied here, so
        that nothing is changed there. They keep their names, so they are not read again.
        """
        folder = UPLOADS / "documents"
        if self.saved.folder != str(folder.resolve()):
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
            for name in self.saved.documents:
                original = Path(self.saved.folder or "") / name
                if original.is_file():
                    shutil.copyfile(original, folder / name)
            self.saved.folder = str(folder.resolve())
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def update_files(self) -> list[str]:
        """Read new and changed files. Returns messages to show."""
        messages = update_files(self.saved)
        self.save()
        return messages

    # Answers

    def remove_unusable_answers(self) -> list[Question]:
        """Remove answers that no longer are valid, and return their questions."""
        removed = remove_unusable_answers(self.saved, self.questions, date.today())
        self.save()
        return removed

    def missing_questions(self) -> list[Question]:
        return [q for q in self.questions if q.field not in self.saved.answers]

    def set_answer(self, question: Question, answer: str) -> None:
        """Save an answer as it was written. It must have passed question.parse."""
        self.saved.answers[question.field] = answer
        self.save()

    def has_files_to_search(self) -> bool:
        return any(not file.searched for file in self._files())

    def find_answers(self) -> list[FoundAnswer]:
        """Look for new answers in files that have not been searched. Raises AiError on failure.

        Nothing is saved until accept_answers, so that the student can check them first.
        """
        cv, documents = self._texts(lambda file: not file.searched)
        found = find_answers(self.questions, cv, documents, date.today())

        # Leave out answers that are the same as before
        old = self.saved.answers
        return [
            answer
            for answer in found
            if answer.question.field not in old
            or answer.question.parse(old[answer.question.field]) != answer.value
        ]

    def accept_answers(self, answers: dict[str, str]) -> None:
        """Save the answers that the student says are right, by field."""
        self.saved.answers |= answers
        for file in self._files():
            file.searched = True
        self.save()

    # Merits

    def has_files_for_merits(self) -> bool:
        return any(not file.in_merits for file in self._files())

    def remove_old_merits(self) -> None:
        """Remove merits that no longer stand in any file."""
        self.saved.merits = valid_merits(self.saved)
        self.save()

    def find_merits(self) -> tuple[str, list[Merit]]:
        """List the merits in new and changed files. Raises AiError on failure.

        Returns the student's name and the merits. Nothing is saved until accept_merits.
        """
        cv, documents = self._texts(lambda file: not file.in_merits)
        return find_merits(cv, documents, valid_merits(self.saved), self.saved.rejected_merits)

    def accept_merits(self, name: str, merits: list[Merit]) -> None:
        """Add the merits that the student has checked."""
        known = valid_merits(self.saved)
        if self.saved.cv and not self.saved.cv.in_merits:
            self.saved.name = name
        for file in self._files():
            file.in_merits = True
        self.saved.merits = known + merits
        self.save()

    def set_merits(self, merits: list[Merit]) -> None:
        """Replace the whole list, after the student has changed it."""
        self.saved.merits = merits
        self.save()

    def correct_merit(self, merit: Merit, text: str) -> Merit | None:
        """Return the merit in the student's own words, or None if the text is empty.

        The wrong text is remembered, so that it is never suggested again.
        """
        self.saved.rejected_merits.append(merit.text)
        return Merit(merit.kind, text, BY_STUDENT) if text else None

    def _files(self) -> list[SavedFile]:
        return [file for file in (self.saved.cv, *self.saved.documents.values()) if file]

    def _texts(self, wanted: Callable[[SavedFile], bool]) -> tuple[str, dict[str, str]]:
        """Return the text of the CV and of the other documents, if they are wanted."""
        cv = self.saved.cv.text if self.saved.cv and wanted(self.saved.cv) else ""
        documents = self.saved.documents.items()
        return cv, {name: file.text for name, file in documents if wanted(file)}


class JobFlow:
    """Finds and judges jobs, writes applications and remembers what the student decides."""

    def __init__(self):
        self.job_searcher = JobSearcher()
        self.memory = JobMemory(JOBS_FILE)
        self.matches: list[Match] = []  # The good jobs, also from earlier runs
        # The website can change a job while others are judged in the background
        self._lock = RLock()

    def load(self) -> None:
        """Read the jobs from earlier runs. If the memory is damaged, MemoryFileError is raised."""
        with self._lock:
            self.matches = load_matches(MATCHES_FILE, date.today())
            self.memory.load(date.today())

    def status(self, job: Job) -> str:
        """Return SEEN, CHOSEN or REJECTED for a job in matches."""
        known = self.memory.jobs.get(job.id)
        return known.status if known else SEEN

    def search(self, profile: Profile, municipalities: dict[str, str]) -> list[Job]:
        """Fetch the ads. Raises requests.RequestException on failure."""
        codes = [municipalities[name] for name in profile.municipalities]
        return self.job_searcher.search_jobs(codes, profile.job_types)

    def suitable_jobs(self, jobs: list[Job], profile: Profile) -> list[Job]:
        """Leave out the jobs that the student cannot take."""
        return filter_jobs(jobs, profile, date.today())

    def new_jobs(self, jobs: list[Job], profile: Profile) -> list[Job]:
        """Return the jobs that are new or need to be judged again."""
        return self.memory.new_jobs(jobs, fingerprint(profile))

    def undecided_jobs(self, jobs: list[Job]) -> list[Job]:
        """Return the jobs that the student has seen without choosing or rejecting them."""
        return self.memory.undecided(jobs)

    def judge(
        self, jobs: list[Job], profile: Profile, on_progress: Callable[[int], None]
    ) -> tuple[list[Match], int]:
        """Let the AI judge every job. Raises AiError on failure.

        Returns the good jobs, best first, and how many could not be judged.
        """
        profile.chosen_jobs = self.memory.chosen_titles()
        profile.rejected_jobs = self.memory.rejected_jobs()
        matches, unfit = find_good_jobs(jobs, profile, on_progress)

        with self._lock:
            unfit_jobs = [match.job for match in unfit]
            self._remember(unfit_jobs, UNFIT, fingerprint=fingerprint(profile))
            judged = {job.id for job in jobs}
            self.matches = [m for m in self.matches if m.job.id not in judged] + matches
            save_matches(self.matches, MATCHES_FILE)
        return matches, len(jobs) - len(matches) - len(unfit)

    def mark_seen(self, matches: list[Match]) -> None:
        """Call this when the jobs have been shown."""
        self._remember([match.job for match in matches], SEEN)

    def reject(self, job: Job, reason: str) -> None:
        self._remember([job], REJECTED, reason)

    def undo_reject(self, job: Job) -> None:
        self._remember([job], SEEN)

    def new_output_folder(self) -> Path:
        """Return a new folder name every time, so that applications are never overwritten."""
        return OUTPUT / datetime.now().strftime("%Y-%m-%d_%H%M%S")

    def write_application(
        self, match: Match, profile: Profile, facts: list[CompanyFact], folder: Path
    ) -> Path:
        """Write and save a CV and a letter. Raises AiError on failure.

        Returns the application's own folder.
        """
        target = save_application(write_application(match, profile, facts), folder)
        self._remember([match.job], CHOSEN)
        return target

    def applications(self) -> list[SavedApplication]:
        """Return every saved application, the latest first."""
        return list_applications(OUTPUT)

    def _remember(
        self, jobs: list[Job], status: str, reason: str = "", fingerprint: str = ""
    ) -> None:
        with self._lock:
            for job in jobs:
                self.memory.remember(job, status, reason, fingerprint)
            self.memory.save()
