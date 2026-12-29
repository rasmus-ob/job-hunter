from pathlib import Path

from applicant.questions import Question, parse_text
from core.privacy import EMAIL, PHONE


def parse_optional(answer: str) -> str:
    return answer


def parse_email(answer: str) -> str:
    if not EMAIL.fullmatch(answer):
        raise ValueError("Skriv en e-postadress, till exempel namn@exempel.se.")
    return answer


def parse_phone(answer: str) -> str:
    if answer and not PHONE.fullmatch(answer):
        raise ValueError("Skriv numret så här: 070-123 45 67")
    return answer


CONTACT_QUESTIONS = [
    Question("name", "Namn", "Vad heter du?", parse_text),
    Question("email", "E-post", "Vilken e-postadress har du?", parse_email),
    Question("phone", "Telefon", "Vilket telefonnummer har du? Enter hoppar över.", parse_phone),
]

# Asked again and again until the student has nothing more to add
JOB_QUESTION = Question(
    "job",
    "Erfarenhet",
    "Vilket jobb eller vilken praktik har du haft? Skriv vad, var och när."
    "\nTill exempel: Kassabiträde, Ica Maxi Sundsvall, juni-augusti 2025"
    "\nTa ett i taget, det senaste först. Tryck Enter när du inte har fler.",
    parse_optional,
)
JOB_DETAILS_QUESTION = Question(
    "job_details",
    "Arbetsuppgifter",
    "Vad gjorde du där, och vad är du nöjd med?"
    "\nTill exempel: Satt i kassan, packade upp varor och lärde upp två nya.",
    parse_optional,
)

# The labels become headings in the CV text
BACKGROUND_QUESTIONS = [
    Question(
        "education",
        "Utbildning",
        "Vilka utbildningar går du eller har du gått? Skriv program, skola och år."
        "\nTill exempel: Systemvetenskap, Mittuniversitetet, 2025-2028. "
        "Teknikprogrammet, Hedbergska, 2022-2025",
        parse_text,
    ),
    Question(
        "other_experience",
        "Annan erfarenhet",
        "Vad har du gjort utanför jobb och skola? Det räknas också."
        "\nTill exempel: tränat ett barnlag, varit barnvakt, drivit UF-företag, byggt en hemsida."
        "\nEnter hoppar över.",
        parse_optional,
    ),
    Question(
        "skills",
        "Kunskaper",
        "Vad kan du? Till exempel program, programspråk, verktyg eller maskiner."
        "\nEnter hoppar över.",
        parse_optional,
    ),
    Question(
        "certificates",
        "Diplom och intyg",
        "Har du några kurser, intyg, diplom eller priser? Till exempel HLR eller truckkort."
        "\nEnter hoppar över.",
        parse_optional,
    ),
    Question(
        "strengths",
        "Styrkor",
        "Vad är du bra på? Ge gärna ett exempel på när du visade det."
        "\nTill exempel: Jag är noggrann. Jag skötte kassan i vår förening i två år."
        "\nEnter hoppar över.",
        parse_optional,
    ),
]


def build_cv_text(answers: dict[str, str], jobs: list[tuple[str, str]]) -> str:
    """Turn the answers into a simple CV, used in the same way as a CV read from a file."""
    contact = [answers[question.field] for question in CONTACT_QUESTIONS]
    sections = {q.label: answers[q.field] for q in BACKGROUND_QUESTIONS}
    sections[JOB_QUESTION.label] = "\n\n".join("\n".join(filter(None, job)) for job in jobs)

    blocks = ["\n".join(filter(None, contact))]
    blocks += [f"{label.upper()}\n{text}" for label, text in sections.items() if text]
    return "\n\n".join(blocks)


def save_cv_text(text: str, folder: Path) -> Path:
    """Save the text as a file of its own, without overwriting an earlier one."""
    folder.mkdir(exist_ok=True)
    path, number = folder / "mitt_cv.txt", 2
    while path.exists():
        path, number = folder / f"mitt_cv_{number}.txt", number + 1
    path.write_text(text + "\n", encoding="utf-8")
    return path
