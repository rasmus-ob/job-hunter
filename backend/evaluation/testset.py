"""A made-up student and saved ads, used to measure how good the matching is."""

import json
from datetime import date
from pathlib import Path

from core.models.job import Job, JobRequirements
from core.profile import JobType, Merit, Profile

FOLDER = Path(__file__).parent
ANSWERS = FOLDER / "answers.json"

STUDENT = Profile(
    cv_text="""\
Alex Påhittad

UTBILDNING
Systemvetenskap, Mittuniversitetet, 2025-2028. Har läst programmering i Python, databaser och webb.
Teknikprogrammet, Hedbergska gymnasiet, 2022-2025

ERFARENHET
Kassabiträde, Ica i Sundsvall, sommaren 2024 och sommaren 2025
Kassa, varuplock och kundservice. Lärde upp två nya sommarjobbare.

ANNAN ERFARENHET
Hjälper en förening med hemsidan och medlemmarnas datorproblem sedan 2024.

KUNSKAPER
Python, SQL, HTML, Git, Windows, Excel
""",
    municipalities=["Sundsvall", "Timrå"],
    job_types=[JobType.SUMMER, JobType.EXTRA],
    available_from=date(2027, 1, 11),
    available_to=None,
    working_times="Heltid juni till augusti. Under terminen bara kvällar och helger.",
    hours_per_week=None,
    is_adult=True,
    preferred_jobs="Helst IT och support. Annars butik, lager, kontor eller café.",
    unwanted_jobs="Telefonförsäljning, dörrförsäljning och vård",
    priorities="Att lära mig något som jag har nytta av i IT-branschen, och tider som går ihop med "
    "studierna",
    dream_job="Systemutvecklare",
    likes_and_dislikes="Gillade att hjälpa kunder och lära upp nya. Tyckte inte om att jobba ensam.",
    driving_licenses=["B"],
    has_car=False,
    studies="Systemvetenskap",
    graduation="juni 2028",
    languages=["svenska", "engelska"],
    name="Alex Påhittad",
    merits=[
        Merit(
            "Jobb",
            "Kassabiträde på Ica i Sundsvall, sommaren 2024 och sommaren 2025. Kassa, varuplock och "
            "kundservice. Lärde upp två nya sommarjobbare.",
            "CV",
        ),
        Merit(
            "Utbildning",
            "Systemvetenskap, Mittuniversitetet, 2025-2028. Har läst programmering i Python, "
            "databaser och webb.",
            "CV",
        ),
        Merit("Utbildning", "Teknikprogrammet, Hedbergska gymnasiet, 2022-2025", "CV"),
        Merit("Kunskap", "Python, SQL, HTML, Git, Windows och Excel", "CV"),
        Merit(
            "Engagemang",
            "Hjälper en förening med hemsidan och medlemmarnas datorproblem sedan 2024.",
            "CV",
        ),
    ],
)


def load_jobs() -> list[Job]:
    items = json.loads((FOLDER / "jobs.json").read_text(encoding="utf-8"))
    for item in items:
        for name in ("must_have", "nice_to_have"):
            item[name] = JobRequirements(**item[name])
    return [Job(**item) for item in items]


def load_answers() -> dict[str, str]:
    """Return "yes", "no" or "unsure" for each job id that has been marked."""
    return json.loads(ANSWERS.read_text(encoding="utf-8")) if ANSWERS.exists() else {}


def save_answers(answers: dict[str, str]) -> None:
    ANSWERS.write_text(json.dumps(answers, indent=2) + "\n", encoding="utf-8")
