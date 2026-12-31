from datetime import date, datetime
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from applicant.background import (
    BACKGROUND_QUESTIONS,
    CONTACT_QUESTIONS,
    JOB_DETAILS_QUESTION,
    JOB_QUESTION,
    build_cv_text,
    save_cv_text,
)
from applicant.cv import CvError, read_cv, read_documents
from applicant.find_answers import find_answers
from applicant.questions import Question, all_questions
from core.ai import AiError
from core.profile import Profile
from job_searcher.job_searcher import JobSearcher
from job_searcher.municipalities import fetch_municipalities
from matching.match import filter_jobs
from matching.rank import Match, find_good_jobs
from writing.save import save_application
from writing.write import write_application

try:
    import readline  # noqa: F401  Makes input() handle backspace after å, ä and ö
except ImportError:
    pass  # Not available on Windows, where it is not needed

OUTPUT = Path(__file__).parent / "output"
CV_FOLDER = Path(__file__).parent / "cv"  # Ignored by git


def read_line(prompt: str) -> str:
    """Ask for a line of text. Half letters, left by some terminals, are removed."""
    return input(prompt).encode("utf-8", "ignore").decode("utf-8").strip()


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

        print("Claude läser och bedömer varje annons. Det kan ta några minuter.")
        try:
            matches, failed = find_good_jobs(
                suitable,
                profile,
                lambda done: print(f"\r{done} av {len(suitable)} klara", end="", flush=True),
            )
        except AiError as error:
            print(error)
            return

        print()
        if failed:
            print(f"{failed} jobb kunde inte bedömas och är inte med.")

        if not matches:
            print("Inget jobb passade tillräckligt bra.")
            return

        print(f"{len(matches)} jobb är värda att söka, de bästa först.")
        for number, match in enumerate(matches, start=1):
            print(f"\n{number}. {match.job.title} ({match.score}/100)")
            print(f"   {match.job.employer}, {match.job.municipality}")
            print(f"   {match.reason}")
            for requirement in match.gaps:
                label = "Saknas" if requirement.met == "no" else "Saknas delvis"
                print(f"   {label}: {requirement.text}")
            for requirement in match.unclear:
                print(f"   Kolla själv: {requirement.text}")
            print(f"   Från dina dokument: {match.facts or 'inget som är relevant för jobbet'}")
            print(f"   {match.job.webpage_url}")

        chosen = self.ask_for_numbers(
            "Vilka jobb vill du söka? Skriv numren (till exempel 1, 3) eller alla. "
            "Tryck Enter för inga.",
            len(matches),
        )
        if not chosen:
            print("Inga ansökningar skrevs.")
            return
        self.write_applications([matches[number - 1] for number in sorted(chosen)], profile)

    def write_applications(self, matches: list[Match], profile: Profile) -> None:
        # A new folder every time, so that earlier applications are never overwritten
        folder = OUTPUT / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        saved = 0

        print()
        for number, match in enumerate(matches, start=1):
            print(f"Skriver ansökan {number} av {len(matches)}: {match.job.title}")
            try:
                save_application(write_application(match, profile), folder)
                saved += 1
            except AiError as error:
                print(f"   Det gick inte: {error}")

        if saved:
            print(f"\n{saved} av {len(matches)} ansökningar finns i {folder}")
            print("Läs igenom dem och rätta det som inte stämmer innan du skickar dem.")

    def create_profile(self, known_municipalities: list[str]) -> Profile:
        cv_path, cv_text = self.ask_for_cv()
        documents = self.ask_for_documents(cv_path)
        if not cv_text:
            cv_text = self.create_cv_text()
        questions = all_questions(known_municipalities)

        answers = self.answers_from_files(questions, cv_text, documents)
        for question in questions:
            if question.field not in answers:
                answers[question.field] = self.ask(question)

        return Profile(cv_text=cv_text, documents=documents, **answers)

    def answers_from_files(
        self, questions: list[Question], cv_text: str, documents: dict[str, str]
    ) -> dict[str, Any]:
        """Return the answers found in the files, except those the user says are wrong."""
        print("\nLäser igenom dina filer...")
        try:
            found = find_answers(questions, cv_text, documents, date.today())
        except AiError as error:
            print(f"{error}\nDu får svara på alla frågor själv.")
            return {}

        if not found:
            print("Hittade inga svar i filerna.")
            return {}

        print("Det här hittade jag:")
        for number, answer in enumerate(found, start=1):
            print(f"{number}. {answer.question.label}: {answer.text} ({answer.source})")

        wrong = self.ask_for_numbers(
            "Tryck Enter om allt stämmer, eller skriv numren på det som är fel "
            "(till exempel 2, 5).",
            len(found),
        )
        return {
            answer.question.field: answer.value
            for number, answer in enumerate(found, start=1)
            if number not in wrong
        }

    def ask_for_numbers(self, prompt: str, highest: int) -> set[int]:
        """Ask for numbers in a list. An empty answer gives none, and "alla" gives all."""
        while True:
            text = read_line(f"\n{prompt}\n> ")
            if text.lower() == "alla":
                return set(range(1, highest + 1))
            numbers = text.replace(",", " ").split()
            if all(n.isdecimal() and 1 <= int(n) <= highest for n in numbers):
                return {int(n) for n in numbers}
            print(f"Skriv bara nummer mellan 1 och {highest}.")

    def create_cv_text(self) -> str:
        """Ask about the student's background, for those who have no CV."""
        print("\nDå gör vi ett CV tillsammans. Ju mer konkret du svarar, desto bättre blir det.")
        answers = {question.field: self.ask(question) for question in CONTACT_QUESTIONS}

        jobs = []
        while job := self.ask(JOB_QUESTION):
            jobs.append((job, self.ask(JOB_DETAILS_QUESTION)))

        answers |= {question.field: self.ask(question) for question in BACKGROUND_QUESTIONS}
        text = build_cv_text(answers, jobs)

        path = save_cv_text(text, CV_FOLDER)
        print(f"\nDina svar finns i {path}")
        print("Ange den filen som ditt CV nästa gång, så slipper du svara igen.")
        return text

    def ask_for_cv(self) -> tuple[str, str]:
        """Return the path and the text of the CV, both empty if there is none."""
        while True:
            try:
                path = read_line(
                    "Var ligger ditt CV? (till exempel cv/mitt_cv.pdf)"
                    "\nHar du inget CV? Tryck Enter, så gör vi ett tillsammans.\n> "
                )
                if not path:
                    return "", ""
                return path, read_cv(path)
            except CvError as error:
                print(error)

    def ask_for_documents(self, cv_path: str) -> dict[str, str]:
        while True:
            folder = read_line(
                "\nI vilken mapp ligger dina andra dokument, till exempel brev, diplom och betyg?"
                "\n(till exempel cv, tryck Enter för att hoppa över)\n> "
            )
            if not folder:
                return {}
            try:
                documents, skipped = read_documents(folder, cv_path)
            except CvError as error:
                print(error)
                continue

            print(f"Läste {len(documents)} dokument: {', '.join(documents) or 'inga'}")
            for name, reason in skipped.items():
                print(f"Hoppade över {name}: {reason}")
            return documents

    def ask(self, question: Question) -> Any:
        """Ask until the answer is valid."""
        while True:
            try:
                return question.parse(read_line(f"\n{question.text}\n> "))
            except ValueError as error:
                print(error)


if __name__ == "__main__":
    load_dotenv()
    JobHunter().run()
