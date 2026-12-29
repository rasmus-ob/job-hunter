from datetime import date, datetime
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from applicant.cv import CvError, read_cv
from applicant.questions import CV_QUESTIONS, Question, required_questions
from core.ai import AiError
from core.models.job import Job
from core.profile import Profile
from job_searcher.job_searcher import JobSearcher
from job_searcher.municipalities import fetch_municipalities
from matching.match import filter_jobs
from matching.rank import pick_best_jobs
from writing.save import save_application
from writing.write import write_application

OUTPUT = Path(__file__).parent / "output"


class JobHunter:
    def __init__(self):
        self.job_searcher = JobSearcher()

    def run(self):
        try:
            municipalities = fetch_municipalities()
            profile = self.create_profile(list(municipalities))

            print("\nSöker jobb...")
            jobs = self.job_searcher.search_jobs(
                [municipalities[name] for name in profile.municipalities],
                [job_type.value for job_type in profile.job_types],
            )
        except requests.RequestException as error:
            print(f"Kunde inte hämta från Arbetsförmedlingen: {error}")
            return

        suitable = filter_jobs(jobs, profile, date.today())

        print(f"Hittade {len(jobs)} jobb, {len(suitable)} är kvar efter bortsorteringen.")

        print("AI:n väljer de bästa jobben. Det kan ta någon minut...")
        try:
            matches = pick_best_jobs(suitable, profile)
        except AiError as error:
            print(error)
            return

        if not matches:
            print("Inget jobb passade tillräckligt bra.")
            return

        for number, match in enumerate(matches, start=1):
            print(f"\n{number}. {match.job.title} ({match.score}/100)")
            print(f"   {match.job.employer}, {match.job.municipality}")
            print(f"   {match.reason}")
            print(f"   Från ditt CV: {match.cv_facts or 'inget som är relevant för jobbet'}")
            print(f"   {match.job.webpage_url}")

        self.write_applications([match.job for match in matches], profile)

    def write_applications(self, jobs: list[Job], profile: Profile) -> None:
        # A new folder every time, so that earlier applications are never overwritten
        folder = OUTPUT / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        saved = 0

        print()
        for number, job in enumerate(jobs, start=1):
            print(f"Skriver ansökan {number} av {len(jobs)}: {job.title}")
            try:
                save_application(write_application(job, profile), folder)
                saved += 1
            except AiError as error:
                print(f"   Det gick inte: {error}")

        if saved:
            print(f"\n{saved} ansökningar finns i {folder}")
            print("Läs igenom dem och rätta det som inte stämmer innan du skickar dem.")

    def create_profile(self, known_municipalities: list[str]) -> Profile:
        cv_text = self.ask_for_cv()
        answers = {
            question.field: self.ask(question)
            for question in required_questions(known_municipalities)
        }
        profile = Profile(cv_text=cv_text, **answers)

        missing = profile.missing_fields()
        for question in CV_QUESTIONS:
            if question.field in missing:
                setattr(profile, question.field, self.ask(question))

        return profile

    def ask_for_cv(self) -> str:
        while True:
            try:
                return read_cv(input("Var ligger ditt CV? (till exempel cv/mitt_cv.pdf)\n> ").strip())
            except CvError as error:
                print(error)

    def ask(self, question: Question) -> Any:
        """Ask until the answer is valid."""
        while True:
            try:
                return question.parse(input(f"\n{question.text}\n> ").strip())
            except ValueError as error:
                print(error)


if __name__ == "__main__":
    load_dotenv()
    JobHunter().run()
