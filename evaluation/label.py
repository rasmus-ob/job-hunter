"""Mark which of the saved jobs suit the made-up student: python -m evaluation.label"""

from evaluation.testset import STUDENT, load_answers, load_jobs, save_answers
from main import read_line

CHOICES = {"j": "yes", "ja": "yes", "n": "no", "nej": "no", "?": "unsure"}
PREVIEW = 1200  # Characters shown before the reader asks for more


def main() -> None:
    jobs, answers = load_jobs(), load_answers()

    print(f"STUDENTEN\n{STUDENT.cv_text}")
    print(f"Vill ha: {STUDENT.preferred_jobs}\nVill inte ha: {STUDENT.unwanted_jobs}")
    print(f"Viktigast: {STUDENT.priorities}\nDrömjobb: {STUDENT.dream_job}")
    print(f"Tidigare jobb: {STUDENT.likes_and_dislikes}")
    print(f"Kan jobba: {STUDENT.working_times}\nHar B-körkort men ingen bil.")
    print("\nVar optimistisk: säg ja även om ett eller två krav saknas, så länge lagen inte stoppar")
    print("studenten, till exempel krav på legitimation, och studenten inte har sagt nej till jobbet.")

    left = [job for job in jobs if job.id not in answers]
    for number, job in enumerate(left, start=len(jobs) - len(left) + 1):
        print(f"\n{'=' * 70}\n{number} av {len(jobs)}: {job.title}")
        details = (job.employer, job.municipality, job.employment_type, job.working_hours_type)
        print(", ".join(filter(None, details)))
        print(f"\n{job.description[:PREVIEW]}")
        if len(job.description) > PREVIEW:
            print("[...] Skriv m för att läsa resten.")

        while (choice := ask()) == "m":
            print(f"\n{job.description[PREVIEW:]}")
        if choice == "q":
            print("Sparat. Kör samma kommando igen för att fortsätta.")
            return
        answers[job.id] = CHOICES[choice]
        save_answers(answers)

    print("\nAlla jobb är markerade. Mät med: .venv/bin/python -m evaluation.measure")


def ask() -> str:
    while True:
        choice = read_line("\nBorde studenten söka? j = ja, n = nej, ? = osäker, q = paus\n> ").lower()
        if choice in CHOICES or choice in ("m", "q"):
            return choice
        print("Svara j, n, ?, m eller q.")


if __name__ == "__main__":
    main()
