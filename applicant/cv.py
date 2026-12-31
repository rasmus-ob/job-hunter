from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError


class CvError(Exception):
    """A CV or document could not be read. The message can be shown to the user."""


def read_cv(path: str) -> str:
    """Return the text of a CV or another document stored as .txt or .pdf."""
    file = Path(path).expanduser()

    if not file.is_file():
        raise CvError(f"Hittar inte filen: {file}")

    suffix = file.suffix.lower()

    try:
        if suffix == ".txt":
            text = _decode(file.read_bytes())
        elif suffix == ".pdf":
            text = "\n".join(page.extract_text() for page in PdfReader(file).pages)
        else:
            raise CvError("Filen måste vara en .txt- eller .pdf-fil.")
    except (OSError, UnicodeDecodeError, PyPdfError, DependencyError) as error:
        raise CvError(f"Kunde inte läsa filen: {file}") from error

    if not text.strip():
        raise CvError("Ingen text hittades. Är det en inskannad bild?")

    return text.strip()


def list_documents(folder: Path, cv: Path) -> list[Path]:
    """Return the files in a folder except the CV and files that the student has not put there."""
    return [
        file
        for file in sorted(folder.iterdir())
        # Windows adds Zone.Identifier files next to downloads that are copied to WSL
        if not file.name.startswith(".") and not file.name.endswith(":Zone.Identifier")
        if file.is_file() and file.resolve() != cv.resolve()
    ]


def _decode(data: bytes) -> str:
    """Decode a text file. Notepad on Windows may save as UTF-16 or cp1252."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")
