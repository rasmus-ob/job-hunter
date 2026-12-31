"""Compare Claude's choices with the marked answers: python -m evaluation.measure"""

from dotenv import load_dotenv

from core.ai import AiError
from evaluation.testset import STUDENT, load_answers, load_jobs
from matching.rank import Match, judge_jobs


def main() -> None:
    answers = load_answers()
    jobs = [job for job in load_jobs() if answers.get(job.id) in ("yes", "no")]
    if not jobs:
        print("Markera jobben först: .venv/bin/python -m evaluation.label")
        return

    print(f"Claude bedömer {len(jobs)} jobb...")
    try:
        matches = judge_jobs(jobs, STUDENT)
    except AiError as error:
        print(error)
        return
    if len(matches) < len(jobs):
        print(f"{len(jobs) - len(matches)} jobb kunde inte bedömas och räknas inte.")

    missed = [m for m in matches if answers[m.job.id] == "yes" and not m.recommended]
    wrong = [m for m in matches if answers[m.job.id] == "no" and m.recommended]
    agreed = len(matches) - len(missed) - len(wrong)

    print(f"\nNi är överens om {agreed} av {len(matches)} jobb ({agreed / len(matches):.0%}).")
    show("Du sa ja, Claude sa nej", missed)
    show("Du sa nej, Claude sa ja", wrong)


def show(heading: str, matches: list[Match]) -> None:
    print(f"\n{heading}: {len(matches)}")
    for match in sorted(matches, key=lambda match: match.score, reverse=True):
        ratings = ", ".join(f"{name} {rating}" for name, rating in match.ratings.items())
        print(f"\n- {match.job.title} ({match.score}/100: {ratings})\n  {match.reason}")
        if match.unwanted:
            print("  Något som studenten inte vill jobba med")
        for requirement in match.requirements:
            if requirement.met != "yes":
                print(f"  Krav: {requirement.text} ({requirement.met}{", lagkrav" if requirement.legal else ""}) \"{requirement.quote}\"")


if __name__ == "__main__":
    load_dotenv()
    main()
