from pathlib import Path

import requests
from dotenv import load_dotenv

from applicant.background import (
    BACKGROUND_QUESTIONS,
    CONTACT_QUESTIONS,
    JOB_DETAILS_QUESTION,
    JOB_QUESTION,
)
from applicant.cv import CvError, read_cv
from applicant.questions import Question, all_questions
from applicant.saved_profile import ProfileError
from core.ai import AiError
from core.models.job import Job
from core.profile import BY_STUDENT, Merit, Profile
from flow import JobFlow, ProfileFlow
from job_searcher.municipalities import fetch_municipalities
from matching.job_memory import MemoryFileError
from matching.rank import Match
from writing.company import CompanyFact, find_company_facts

try:
    import readline  # noqa: F401  Makes input() handle backspace after å, ä and ö
except ImportError:
    pass  # Not available on Windows, where it is not needed


def read_line(prompt: str) -> str:
    """Ask for a line of text. Half letters, left by some terminals, are removed."""
    return input(prompt).encode("utf-8", "ignore").decode("utf-8").strip()


class JobHunter:
    def __init__(self):
        self.jobs = JobFlow()

    def run(self):
        try:
            municipalities = fetch_municipalities()
            profile = self.create_profile(list(municipalities))

            print("\nSöker jobb...")
            jobs = self.jobs.search(profile, municipalities)
        except requests.RequestException as error:
            print(f"Kunde inte hämta från Arbetsförmedlingen: {error}")
            return

        suitable = self.jobs.suitable_jobs(jobs, profile)
        print(f"Hittade {len(jobs)} jobb, {len(suitable)} är kvar efter bortsorteringen.")

        try:
            self.jobs.load()
        except MemoryFileError as error:
            print(f"{error}\nAlla jobb räknas som nya.")
        new = self.choose_new_jobs(suitable, profile)
        if not new:
            print("Det finns inga nya jobb just nu.")
            return

        print("Claude läser och bedömer varje annons. Det kan ta några minuter.")
        try:
            matches, failed = self.jobs.judge(
                new,
                profile,
                lambda done: print(f"\r{done} av {len(new)} klara", end="", flush=True),
            )
        except AiError as error:
            print(error)
            return

        print()
        if failed:
            print(f"{failed} jobb kunde inte bedömas och är inte med. De provas igen nästa gång.")

        if not matches:
            print("Inget nytt jobb passade tillräckligt bra.")
            return

        self.show_matches(matches)
        self.jobs.mark_seen(matches)

        chosen = self.ask_for_numbers(
            "Vilka jobb vill du söka? Skriv numren (till exempel 1, 3) eller alla. "
            "Tryck Enter för inga.",
            len(matches),
        )
        if len(chosen) < len(matches):
            self.ask_for_rejected(matches, chosen)
        if not chosen:
            print("Inga ansökningar skrevs.")
            return
        self.write_applications([matches[number - 1] for number in sorted(chosen)], profile)

    def choose_new_jobs(self, jobs: list[Job], profile: Profile) -> list[Job]:
        """Leave out jobs from earlier runs, but offer those the student has not decided on."""
        new = self.jobs.new_jobs(jobs, profile)
        print(f"{len(new)} av dem är nya eller behöver bedömas igen.")

        undecided = self.jobs.undecided_jobs(jobs)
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

    def ask_for_rejected(self, matches: list[Match], chosen: set[int]) -> None:
        """Ask which jobs the student does not want, and why."""
        rejected = self.ask_for_numbers(
            "Är det några jobb du inte vill ha? Skriv numren, så lär sig programmet av det. "
            "Tryck Enter för inga.",
            len(matches),
        )
        for number in sorted(rejected - chosen):
            job = matches[number - 1].job
            reason = read_line(f"\nVarför inte {job.title}? Enter hoppar över.\n> ")
            self.jobs.reject(job, reason)

    def write_applications(self, matches: list[Match], profile: Profile) -> None:
        folder = self.jobs.new_output_folder()
        saved = 0

        print()
        for number, match in enumerate(matches, start=1):
            print(f"Skriver ansökan {number} av {len(matches)}: {match.job.title}")
            try:
                facts = self.read_company(match.job)
                self.jobs.write_application(match, profile, facts, folder)
            except AiError as error:
                print(f"   Det gick inte: {error}")
                continue
            saved += 1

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
        flow = ProfileFlow(all_questions(known_municipalities))
        try:
            flow.load()
        except ProfileError as error:
            print(f"{error}\nVi börjar om från början.")
        is_new = flow.saved.cv is None

        if is_new:
            self.choose_cv(flow)
        for message in flow.update_files():
            print(message)
        for question in flow.remove_unusable_answers():
            print(f"{question.label} stämmer inte längre och behöver ett nytt svar.")

        self.search_files(flow)
        self.search_merits(flow)
        for question in flow.missing_questions():
            flow.set_answer(question, self.ask(question))
        if not is_new:
            self.review(flow)

        return flow.build()

    def review(self, flow: ProfileFlow) -> None:
        """Show the saved profile and let the user change it until everything is right."""
        saved, questions = flow.saved, flow.questions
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
                self.choose_cv(flow)
            if 2 in wrong:
                self.choose_folder(flow)
            if 3 in wrong:
                flow.set_merits(self.check_merits(flow, saved.merits) + self.ask_for_merits())
            for number, question in enumerate(questions, start=4):
                if number in wrong:
                    flow.set_answer(question, self.ask(question))

            for message in flow.update_files():
                print(message)
            self.search_files(flow)
            self.search_merits(flow)

    def search_files(self, flow: ProfileFlow) -> None:
        """Look for answers in files that have not been searched, and let the user check them."""
        if not flow.has_files_to_search():
            return

        print("\nLetar efter svar i dina filer...")
        try:
            found = flow.find_answers()
        except AiError as error:
            print(f"{error}\nSvaren i filerna används inte den här gången.")
            return

        if found:
            print("Det här hittade jag:")
            for number, answer in enumerate(found, start=1):
                old = flow.saved.answers.get(answer.question.field)
                before = f", tidigare: {old or '-'}" if old is not None else ""
                print(f"{number}. {answer.question.label}: {answer.text} ({answer.source}){before}")
            wrong = self.ask_for_numbers(
                "Tryck Enter om allt stämmer, eller skriv numren på det som är fel "
                "(till exempel 2, 5).",
                len(found),
            )
            found = [a for number, a in enumerate(found, start=1) if number not in wrong]
        else:
            print("Hittade inga nya svar i filerna.")
        flow.accept_answers({answer.question.field: answer.text for answer in found})

    def search_merits(self, flow: ProfileFlow) -> None:
        """List the merits in new and changed files, and let the user check the new ones."""
        if not flow.has_files_for_merits():
            flow.remove_old_merits()
            return

        is_first = not flow.saved.merits
        print("\nGör en lista över dina meriter...")
        try:
            name, found = flow.find_merits()
        except AiError as error:
            print(f"{error}\nMeritlistan uppdateras inte den här gången.")
            return

        if found:
            print("Det här hittade jag:" if is_first else "Det här är nytt:")
            found = self.check_merits(flow, found)
        else:
            print("Hittade inga nya meriter.")
        if is_first:
            found += self.ask_for_merits()
        flow.accept_merits(name, found)

    def check_merits(self, flow: ProfileFlow, merits: list[Merit]) -> list[Merit]:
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
                text = read_line(
                    f"\n{merit.text}\nSkriv hur det ska stå, eller tryck Enter för att ta bort.\n> "
                )
                if corrected := flow.correct_merit(merit, text):
                    checked.append(corrected)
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

    def choose_cv(self, flow: ProfileFlow) -> None:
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

        if flow.saved.folder is None:
            self.choose_folder(flow)
        flow.set_cv(Path(path).expanduser().resolve() if path else self.create_cv(flow))

    def choose_folder(self, flow: ProfileFlow) -> None:
        while True:
            folder = read_line(
                "\nI vilken mapp ligger dina andra dokument, till exempel brev, diplom och betyg?"
                "\n(till exempel cv, tryck Enter om du inte har några)\n> "
            )
            path = Path(folder).expanduser().resolve()
            if not folder or path.is_dir():
                break
            print(f"Hittar inte mappen: {path}")

        flow.set_folder(path if folder else None)

    def create_cv(self, flow: ProfileFlow) -> Path:
        """Ask about the student's background and save the answers as a CV."""
        print("\nDå gör vi ett CV tillsammans. Ju mer konkret du svarar, desto bättre blir det.")
        answers = {question.field: self.ask(question) for question in CONTACT_QUESTIONS}

        jobs = []
        while job := self.ask(JOB_QUESTION):
            jobs.append((job, self.ask(JOB_DETAILS_QUESTION)))

        answers |= {question.field: self.ask(question) for question in BACKGROUND_QUESTIONS}

        path = flow.create_cv(answers, jobs)
        print(f"\nDina svar finns i {path}")
        print("Du kan ändra i filen när du vill. Programmet läser om den nästa gång.")
        return path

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
