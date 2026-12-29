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


def read_documents(folder: str, cv_path: str) -> tuple[dict[str, str], dict[str, str]]:
    """Read every document in a folder except the CV.

    Returns the texts and the reasons why files were skipped, both by file name.
    """
    directory = Path(folder).expanduser()
    if not directory.is_dir():
        raise CvError(f"Hittar inte mappen: {directory}")

    cv = Path(cv_path).expanduser().resolve()
    texts, skipped = {}, {}

    for file in sorted(directory.iterdir()):
        # Windows adds Zone.Identifier files next to downloads that are copied to WSL
        hidden = file.name.startswith(".") or file.name.endswith(":Zone.Identifier")
        if hidden or not file.is_file() or file.resolve() == cv:
            continue
        try:
            texts[file.name] = read_cv(str(file))
        except CvError as error:
            skipped[file.name] = str(error)

    return texts, skipped


def _decode(data: bytes) -> str:
    """Decode a text file. Notepad on Windows may save as UTF-16 or cp1252."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")
