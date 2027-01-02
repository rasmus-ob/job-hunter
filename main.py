from datetime import date, datetime
from pathlib import Path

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
from applicant.cv import CvError, read_cv
from applicant.find_answers import find_answers
from applicant.merits import find_merits
from applicant.questions import Question, all_questions
from applicant.saved_profile import (
    ProfileError,
    SavedProfile,
    build_profile,
    load_profile,
    remove_unusable_answers,
    save_profile,
    update_files,
    valid_merits,
)
from core.ai import AiError
from core.models.job import Job
from core.profile import BY_STUDENT, Merit, Profile
from job_searcher.job_searcher import JobSearcher
from job_searcher.municipalities import fetch_municipalities
from matching.job_memory import (
    CHOSEN,
    REJECTED,
    SEEN,
    UNFIT,
    JobMemory,
    MemoryFileError,
)
from matching.match import filter_jobs
from matching.rank import Match, find_good_jobs, fingerprint
from writing.company import CompanyFact, find_company_facts
from writing.save import save_application
from writing.write import write_application

try:
    import readline  # noqa: F401  Makes input() handle backspace after å, ä and ö
except ImportError:
    pass  # Not available on Windows, where it is not needed

OUTPUT = Path(__file__).parent / "output"
CV_FOLDER = Path(__file__).parent / "cv"  # Ignored by git
PROFILE_FILE = Path(__file__).parent / "saved" / "profile.json"  # Ignored by git
JOBS_FILE = PROFILE_FILE.with_name("jobs.json")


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
                profile.job_types,
            )
        except requests.RequestException as error:
            print(f"Kunde inte hämta från Arbetsförmedlingen: {error}")
            return

        suitable = filter_jobs(jobs, profile, date.today())
        print(f"Hittade {len(jobs)} jobb, {len(suitable)} är kvar efter bortsorteringen.")

        memory = self.load_memory()
        new = self.choose_new_jobs(suitable, memory, fingerprint(profile))
        if not new:
            print("Det finns inga nya jobb just nu.")
            return
        profile.chosen_jobs = memory.chosen_titles()
        profile.rejected_jobs = memory.rejected_jobs()

        print("Claude läser och bedömer varje annons. Det kan ta några minuter.")
        try:
            matches, unfit = find_good_jobs(
                new,
                profile,
                lambda done: print(f"\r{done} av {len(new)} klara", end="", flush=True),
            )
        except AiError as error:
            print(error)
            return

        print()
        if failed := len(new) - len(matches) - len(unfit):
            print(f"{failed} jobb kunde inte bedömas och är inte med. De provas igen nästa gång.")

        for match in unfit:
            memory.remember(match.job, UNFIT, fingerprint=fingerprint(profile))
        memory.save()

        if not matches:
            print("Inget nytt jobb passade tillräckligt bra.")
            return

        self.show_matches(matches)
        for match in matches:
            memory.remember(match.job, SEEN)
        memory.save()

        chosen = self.ask_for_numbers(
            "Vilka jobb vill du söka? Skriv numren (till exempel 1, 3) eller alla. "
            "Tryck Enter för inga.",
            len(matches),
        )
        if len(chosen) < len(matches):
            self.ask_for_rejected(matches, chosen, memory)
        if not chosen:
            print("Inga ansökningar skrevs.")
            return
        self.write_applications(
            [matches[number - 1] for number in sorted(chosen)], profile, memory
        )

    def load_memory(self) -> JobMemory:
        memory = JobMemory(JOBS_FILE)
        try:
            memory.load(date.today())
        except MemoryFileError as error:
            print(f"{error}\nAlla jobb räknas som nya.")
        return memory

    def choose_new_jobs(self, jobs: list[Job], memory: JobMemory, fingerprint: str) -> list[Job]:
        """Leave out jobs from earlier runs, but offer those the student has not decided on."""
        new = memory.new_jobs(jobs, fingerprint)
        print(f"{len(new)} av dem är nya eller behöver bedömas igen.")

        undecided = memory.undecided(jobs)
        if undecided:
            answer = read_line(
                f"\nDu har sett {len(undecided)} jobb tidigare utan att välja eller neka dem. "
                "Vill du ha med dem igen?\nSkriv ja, eller tryck Enter för nej.\n> "
            )
            if answer.lower() in ("ja", "j"):
                new += undecided
        return new

    def show_matches(self, matches: list[Match]) -> None:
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
            print(f"   Dina meriter: {match.facts or 'inget som är relevant för jobbet'}")
            print(f"   {match.job.webpage_url}")

    def ask_for_rejected(
        self, matches: list[Match], chosen: set[int], memory: JobMemory
    ) -> None:
        """Ask which jobs the student does not want, and why."""
        rejected = self.ask_for_numbers(
            "Är det några jobb du inte vill ha? Skriv numren, så lär sig programmet av det. "
            "Tryck Enter för inga.",
            len(matches),
        )
        for number in sorted(rejected - chosen):
            job = matches[number - 1].job
            reason = read_line(f"\nVarför inte {job.title}? Enter hoppar över.\n> ")
            memory.remember(job, REJECTED, reason)
            memory.save()

    def write_applications(
        self, matches: list[Match], profile: Profile, memory: JobMemory
    ) -> None:
        # A new folder every time, so that earlier applications are never overwritten
        folder = OUTPUT / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        saved = 0

        print()
        for number, match in enumerate(matches, start=1):
            print(f"Skriver ansökan {number} av {len(matches)}: {match.job.title}")
            try:
                facts = self.read_company(match.job)
                save_application(write_application(match, profile, facts), folder)
            except AiError as error:
                print(f"   Det gick inte: {error}")
                continue
            saved += 1
            memory.remember(match.job, CHOSEN)
            memory.save()

        if saved:
            print(f"\n{saved} av {len(matches)} ansökningar finns i {folder}")
            print("Läs igenom dem och rätta det som inte stämmer innan du skickar dem.")

    def read_company(self, job: Job) -> list[CompanyFact]:
        """Look for facts on the employer's website. The letter can be written without them."""
        if not job.employer_url:
            return []
        try:
            facts = find_company_facts(job)
        except AiError as error:
            print(f"   Kunde inte läsa om företaget: {error}")
            return []
        if facts:
            print(f"   Hittade fakta på företagets sida: {len(facts)}")
        else:
            print("   Hittade inget användbart på företagets sida.")
        return facts

    def create_profile(self, known_municipalities: list[str]) -> Profile:
        """Use the saved profile, and ask only about what is missing, new or outdated."""
        questions = all_questions(known_municipalities)
        try:
            saved = load_profile(PROFILE_FILE)
        except ProfileError as error:
            print(f"{error}\nVi börjar om från början.")
            saved = SavedProfile()
        is_new = saved.cv is None

        if is_new:
            self.choose_cv(saved)
        for message in update_files(saved):
            print(message)
        for question in remove_unusable_answers(saved, questions, date.today()):
            print(f"{question.label} stämmer inte längre och behöver ett nytt svar.")
        save_profile(saved, PROFILE_FILE)

        self.search_files(saved, questions)
        self.search_merits(saved)
        self.ask_missing(saved, questions)
        if not is_new:
            self.review(saved, questions)

        return build_profile(saved, questions)

    def review(self, saved: SavedProfile, questions: list[Question]) -> None:
        """Show the saved profile and let the user change it until everything is right."""
        while True:
            print("\nDin profil:")
            print(f"1. CV: {saved.cv_path}")
            print(f"2. Andra dokument: {', '.join(saved.documents) or 'inga'}")
            print(f"3. Meritlista: {len(saved.merits)} meriter")
            for number, question in enumerate(questions, start=4):
                print(f"{number}. {question.label}: {saved.answers[question.field] or '-'}")

            wrong = self.ask_for_numbers(
                "Tryck Enter om allt stämmer, eller skriv numren på det du vill ändra "
                "(till exempel 2, 5).",
                len(questions) + 3,
            )
            if not wrong:
                return

            if 1 in wrong:
                self.choose_cv(saved)
            if 2 in wrong:
                self.choose_folder(saved)
            if 3 in wrong:
                saved.merits = self.check_merits(saved, saved.merits)
                saved.merits += self.ask_for_merits()
            for number, question in enumerate(questions, start=4):
                if number in wrong:
                    saved.answers[question.field] = self.ask(question)

            for message in update_files(saved):
                print(message)
            save_profile(saved, PROFILE_FILE)
            self.search_files(saved, questions)
            self.search_merits(saved)

    def search_files(self, saved: SavedProfile, questions: list[Question]) -> None:
        """Look for answers in files that have not been searched, and let the user check them."""
        cv = saved.cv if not saved.cv.searched else None
        documents = {name: file for name, file in saved.documents.items() if not file.searched}
        if not cv and not documents:
            return

        print("\nLetar efter svar i dina filer...")
        try:
            found = find_answers(
                questions,
                cv.text if cv else "",
                {name: file.text for name, file in documents.items()},
                date.today(),
            )
        except AiError as error:
            print(f"{error}\nSvaren i filerna används inte den här gången.")
            return

        # Do not ask about answers that are the same as before
        found = [
            answer
            for answer in found
            if answer.question.field not in saved.answers
            or answer.question.parse(saved.answers[answer.question.field]) != answer.value
        ]

        if found:
            print("Det här hittade jag:")
            for number, answer in enumerate(found, start=1):
                old = saved.answers.get(answer.question.field)
                before = f", tidigare: {old or '-'}" if old is not None else ""
                print(f"{number}. {answer.question.label}: {answer.text} ({answer.source}){before}")
            wrong = self.ask_for_numbers(
                "Tryck Enter om allt stämmer, eller skriv numren på det som är fel "
                "(till exempel 2, 5).",
                len(found),
            )
            for number, answer in enumerate(found, start=1):
                if number not in wrong:
                    saved.answers[answer.question.field] = answer.text
        else:
            print("Hittade inga nya svar i filerna.")

        for file in [saved.cv, *saved.documents.values()]:
            file.searched = True
        save_profile(saved, PROFILE_FILE)

    def search_merits(self, saved: SavedProfile) -> None:
        """List the merits in new and changed files, and let the user check the new ones."""
        is_first = not saved.merits
        cv = saved.cv if not saved.cv.in_merits else None
        documents = {name: file for name, file in saved.documents.items() if not file.in_merits}
        known = valid_merits(saved)

        if cv or documents:
            print("\nGör en lista över dina meriter...")
            try:
                name, found = find_merits(
                    cv.text if cv else "",
                    {name: file.text for name, file in documents.items()},
                    known,
                    saved.rejected_merits,
                )
            except AiError as error:
                print(f"{error}\nMeritlistan uppdateras inte den här gången.")
                return

            if found:
                print("Det här hittade jag:" if is_first else "Det här är nytt:")
                found = self.check_merits(saved, found)
            else:
                print("Hittade inga nya meriter.")
            if is_first:
                found += self.ask_for_merits()

            known += found
            saved.name = name if cv else saved.name
            for file in [saved.cv, *saved.documents.values()]:
                file.in_merits = True

        saved.merits = known
        save_profile(saved, PROFILE_FILE)

    def check_merits(self, saved: SavedProfile, merits: list[Merit]) -> list[Merit]:
        """Show merits until the user says that they are right. Returns the corrected ones."""
        while merits:
            for number, merit in enumerate(merits, start=1):
                print(f"{number}. {merit.kind}: {merit.text} ({merit.source})")
                if merit.source != BY_STUDENT and not merit.quote:
                    print("   Obs: jag hittar inte det här ordagrant i filen. Stämmer det?")

            wrong = self.ask_for_numbers(
                "Tryck Enter om allt stämmer, eller skriv numren på det du vill ändra eller "
                "ta bort (till exempel 2, 5).",
                len(merits),
            )
            if not wrong:
                break

            checked = []
            for number, merit in enumerate(merits, start=1):
                if number not in wrong:
                    checked.append(merit)
                    continue
                saved.rejected_merits.append(merit.text)
                text = read_line(
                    f"\n{merit.text}\nSkriv hur det ska stå, eller tryck Enter för att ta bort.\n> "
                )
                if text:
                    checked.append(Merit(merit.kind, text, BY_STUDENT))
            merits = checked
            print()
        return merits

    def ask_for_merits(self) -> list[Merit]:
        """Ask for merits that are not in the files."""
        merits = []
        prompt = "Saknas något? Skriv en merit i taget, och tryck Enter när du är klar."
        while text := read_line(f"\n{prompt}\n> "):
            merits.append(Merit("Övrigt", text, BY_STUDENT))
            prompt = "Något mer?"
        return merits

    def ask_missing(self, saved: SavedProfile, questions: list[Question]) -> None:
        for question in questions:
            if question.field not in saved.answers:
                saved.answers[question.field] = self.ask(question)
                save_profile(saved, PROFILE_FILE)  # Nothing is lost if the program is stopped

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

    def choose_cv(self, saved: SavedProfile) -> None:
        """Ask for the CV, or create one from questions if the student has none."""
        while True:
            path = read_line(
                "\nVar ligger ditt CV? (till exempel cv/mitt_cv.pdf)"
                "\nHar du inget CV? Tryck Enter, så gör vi ett tillsammans.\n> "
            )
            try:
                if path:
                    read_cv(path)
                break
            except CvError as error:
                print(error)

        if saved.folder is None:
            self.choose_folder(saved)
        saved.cv_path = str(Path(path).expanduser().resolve() if path else self.create_cv())

    def choose_folder(self, saved: SavedProfile) -> None:
        while True:
            folder = read_line(
                "\nI vilken mapp ligger dina andra dokument, till exempel brev, diplom och betyg?"
                "\n(till exempel cv, tryck Enter om du inte har några)\n> "
            )
            path = Path(folder).expanduser().resolve()
            if not folder or path.is_dir():
                break
            print(f"Hittar inte mappen: {path}")

        saved.folder = str(path) if folder else ""
        saved.documents, saved.skipped = {}, {}

    def create_cv(self) -> Path:
        """Ask about the student's background and save the answers as a CV."""
        print("\nDå gör vi ett CV tillsammans. Ju mer konkret du svarar, desto bättre blir det.")
        answers = {question.field: self.ask(question) for question in CONTACT_QUESTIONS}

        jobs = []
        while job := self.ask(JOB_QUESTION):
            jobs.append((job, self.ask(JOB_DETAILS_QUESTION)))

        answers |= {question.field: self.ask(question) for question in BACKGROUND_QUESTIONS}

        path = save_cv_text(build_cv_text(answers, jobs), CV_FOLDER)
        print(f"\nDina svar finns i {path}")
        print("Du kan ändra i filen när du vill. Programmet läser om den nästa gång.")
        return path.resolve()

    def ask(self, question: Question) -> str:
        """Ask until the answer is valid, and return it as it was written."""
        while True:
            answer = read_line(f"\n{question.text}\n> ")
            try:
                question.parse(answer)
                return answer
            except ValueError as error:
                print(error)


if __name__ == "__main__":
    load_dotenv()
    JobHunter().run()
