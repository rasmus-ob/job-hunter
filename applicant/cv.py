from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError


class CvError(Exception):
    """The CV could not be read. The message can be shown to the user."""


def read_cv(path: str) -> str:
    """Return the text of a CV stored as .txt or .pdf."""
    file = Path(path).expanduser()

    if not file.is_file():
        raise CvError(f"Hittar inte filen: {file}")

    suffix = file.suffix.lower()

    try:
        if suffix == ".txt":
            text = file.read_text(encoding="utf-8-sig")
        elif suffix == ".pdf":
            text = "\n".join(page.extract_text() for page in PdfReader(file).pages)
        else:
            raise CvError("CV:t måste vara en .txt- eller .pdf-fil.")
    except (OSError, UnicodeDecodeError, PyPdfError, DependencyError) as error:
        raise CvError(f"Kunde inte läsa filen: {file}") from error

    if not text.strip():
        raise CvError("Ingen text hittades. Är CV:t en inskannad bild?")

    return text.strip()
