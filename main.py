from datetime import date
from typing import Any

import requests

from applicant.cv import CvError, read_cv
from applicant.questions import CV_QUESTIONS, Question, required_questions
from core.profile import Profile
from job_searcher.job_searcher import JobSearcher
from job_searcher.municipalities import fetch_municipalities
from matching.match import filter_jobs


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

        for job in suitable:
            print(f"- {job.title} | {job.employer} | {job.municipality} | {job.employment_type}")

        print(f"Hittade {len(jobs)} jobb, {len(suitable)} är kvar efter bortsorteringen.")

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
    JobHunter().run()
