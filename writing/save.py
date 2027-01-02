import re
from pathlib import Path

from writing.cv_file import cv_to_pdf, cv_to_text
from writing.write import Application


def save_application(application: Application, folder: Path) -> Path:
    """Save the CV, the letter and the ad's details as text files in a folder of their own."""
    job = application.job
    title = re.sub(r"\W+", "-", job.title.lower()).strip("-")[:40].strip("-")
    target = folder / f"{title}-{job.id}"
    target.mkdir(parents=True)

    details = [
        ("Jobb", job.title),
        ("Arbetsgivare", job.employer),
        ("Ort", job.municipality),
        ("Sista ansökningsdag", job.application_deadline[:10]),
        ("Annons", job.webpage_url),
        ("Ansök via länk", job.application_url),
        ("Ansök via e-post", job.application_email),
    ]
    # Lets the student check what the letter says about the company
    for fact in application.company_facts:
        details.append(("Om företaget", f"{fact.text} ({fact.source})"))
    files = {
        "cv.txt": cv_to_text(application.cv),
        "brev.txt": application.letter,
        "annons.txt": "\n".join(f"{label}: {value}" for label, value in details if value),
    }
    for name, text in files.items():
        (target / name).write_text(text + "\n", encoding="utf-8")

    cv_to_pdf(application.cv, target / "cv.pdf")

    return target
