from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from core.profile import JobType

LICENSES = {
    "AM", "A1", "A2", "A", "B", "BE", "C1", "C1E", "C", "CE", "D1", "D1E", "D", "DE",
}


@dataclass
class Question:
    field: str  # The Profile field that the answer belongs to
    label: str  # Short name, used when a found answer is shown
    text: str
    parse: Callable[[str], Any]  # Raises ValueError with a message for the user


def parse_text(answer: str) -> str:
    if not answer:
        raise ValueError("Du måste skriva ett svar.")
    return answer


def parse_optional(answer: str) -> str:
    return answer


def parse_list(answer: str) -> list[str]:
    items = [item.strip() for item in answer.split(",") if item.strip()]
    if not items:
        raise ValueError("Du måste skriva minst ett svar.")
    return items


def parse_yes_no(answer: str) -> bool:
    answers = {"ja": True, "j": True, "nej": False, "n": False}
    if answer.lower() not in answers:
        raise ValueError("Svara ja eller nej.")
    return answers[answer.lower()]


def parse_date(answer: str) -> date:
    try:
        return date.fromisoformat(answer)
    except ValueError:
        raise ValueError("Skriv datumet så här: 2027-06-07") from None


def parse_optional_date(answer: str) -> date | None:
    return parse_date(answer) if answer else None


def parse_hours(answer: str) -> int | None:
    if not answer:
        return None
    if not answer.isdecimal() or not 1 <= int(answer) <= 60:
        raise ValueError("Skriv ett heltal mellan 1 och 60.")
    return int(answer)


def parse_job_types(answer: str) -> list[JobType]:
    if answer.lower() == "alla":
        return list(JobType)

    choices = {str(number): job_type for number, job_type in enumerate(JobType, start=1)}
    choices |= {job_type.value: job_type for job_type in JobType}
    chosen = []
    for item in parse_list(answer.lower()):
        if item not in choices:
            raise ValueError(f"Skriv nummer mellan 1 och {len(JobType)}, till exempel 1, 2.")
        chosen.append(choices[item])
    return list(dict.fromkeys(chosen))


def parse_licenses(answer: str) -> list[str]:
    if answer.lower() in ("nej", "inget", "inga"):
        return []
    licenses = [item.upper() for item in parse_list(answer)]
    for item in licenses:
        if item not in LICENSES:
            raise ValueError(f"Känner inte igen körkortet {item}. Skriv till exempel B, eller inget.")
    return licenses


def parse_municipalities(answer: str, known: list[str]) -> list[str]:
    names = {name.lower(): name for name in known}
    chosen = []
    for item in parse_list(answer):
        if item.lower() not in names:
            raise ValueError(f"Hittar ingen kommun som heter {item}.")
        chosen.append(names[item.lower()])
    return chosen


def all_questions(known_municipalities: list[str]) -> list[Question]:
    """Return everything a search needs, in the order it is asked."""
    return [
        Question(
            "municipalities",
            "Kommuner",
            "Vilka kommuner kan du jobba i? Skriv den du helst vill ha först, med komma emellan.",
            lambda answer: parse_municipalities(answer, known_municipalities),
        ),
        Question(
            "job_types",
            "Typ av jobb",
            "Vad söker du? Skriv ett eller flera nummer, till exempel 1, 2, eller alla."
            "\n1 = sommarjobb och säsongsjobb"
            "\n2 = extrajobb vid behov"
            "\n3 = deltid"
            "\n4 = vikariat och andra tidsbegränsade jobb",
            parse_job_types,
        ),
        Question(
            "available_from",
            "Kan jobba från",
            "Från vilket datum kan du jobba? (ÅÅÅÅ-MM-DD)",
            parse_date,
        ),
        Question(
            "available_to",
            "Kan jobba till",
            "Till vilket datum? Tryck Enter om det inte finns något slut.",
            parse_optional_date,
        ),
        Question(
            "working_times",
            "Dagar och tider",
            "Vilka dagar och tider kan du jobba?",
            parse_text,
        ),
        Question(
            "hours_per_week",
            "Timmar i veckan",
            "Hur många timmar i veckan? Tryck Enter om det inte spelar någon roll.",
            parse_hours,
        ),
        Question(
            "is_adult",
            "Fyllt 18",
            "Har du fyllt 18? (ja/nej)",
            parse_yes_no,
        ),
        Question(
            "preferred_jobs",
            "Vill jobba med",
            "Vilken typ av jobb vill du helst ha?",
            parse_text,
        ),
        Question(
            "unwanted_jobs",
            "Vill inte jobba med",
            "Finns det något du inte vill eller kan jobba med?",
            parse_text,
        ),
        Question(
            "priorities",
            "Viktigast",
            "Vad är viktigast för dig i ett jobb? Skriv det viktigaste först."
            "\nTill exempel: rätt bransch, lön, nära hemmet, passande tider, bra kollegor."
            "\nEnter hoppar över.",
            parse_optional,
        ),
        Question(
            "dream_job",
            "Drömjobb",
            "Vad vill du jobba med efter studierna? Enter hoppar över.",
            parse_optional,
        ),
        Question(
            "likes_and_dislikes",
            "Bra och dåligt",
            "Vad har du tyckt om och inte tyckt om på tidigare jobb, praktik eller i skolan?"
            "\nTill exempel: Gillade att hjälpa kunder, tyckte inte om att sitta still."
            "\nEnter hoppar över.",
            parse_optional,
        ),
        Question(
            "driving_licenses",
            "Körkort",
            "Vilket körkort har du? Skriv inget om du saknar.",
            parse_licenses,
        ),
        Question(
            "has_car",
            "Tillgång till bil",
            "Har du tillgång till bil? (ja/nej)",
            parse_yes_no,
        ),
        Question(
            "studies",
            "Studier",
            "Vad pluggar du?",
            parse_text,
        ),
        Question(
            "graduation",
            "Klar med studierna",
            "När är du klar med studierna?",
            parse_text,
        ),
        Question(
            "languages",
            "Språk",
            "Vilka språk talar du? Skriv med komma emellan.",
            parse_list,
        ),
    ]
