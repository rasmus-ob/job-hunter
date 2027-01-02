import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from applicant.cv import CvError, list_documents, read_cv
from applicant.questions import Question
from core.ai import has_quote
from core.privacy import remove_contact_details
from core.profile import BY_STUDENT, Merit, Profile


class ProfileError(Exception):
    """The saved profile could not be read."""


@dataclass
class SavedFile:
    text: str
    hash: str  # Changes when the file changes
    searched: bool = False  # True when Claude has looked for answers in it
    in_merits: bool = False  # True when its merits are in the list


@dataclass
class SavedProfile:
    """Everything the student has told us, kept between runs."""

    cv_path: str = ""
    cv: SavedFile | None = None
    folder: str | None = None  # None = not asked yet, empty = no other documents
    documents: dict[str, SavedFile] = field(default_factory=dict)  # By file name
    skipped: dict[str, str] = field(default_factory=dict)  # Unreadable files: name -> hash
    answers: dict[str, str] = field(default_factory=dict)  # Question field -> answer as written
    name: str = ""
    merits: list[Merit] = field(default_factory=list)
    rejected_merits: list[str] = field(default_factory=list)  # Wrong according to the student


def load_profile(path: Path) -> SavedProfile:
    """Return the saved profile, or an empty one if nothing is saved.

    A damaged file is kept under another name, and ProfileError is raised.
    """
    if not path.exists():
        return SavedProfile()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        data["cv"] = SavedFile(**data["cv"]) if data["cv"] else None
        data["documents"] = {name: SavedFile(**item) for name, item in data["documents"].items()}
        data["merits"] = [Merit(**item) for item in data.get("merits", [])]
        return SavedProfile(**data)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        damaged = path.with_name("profile_damaged.json")
        path.replace(damaged)
        raise ProfileError(
            f"Den sparade profilen gick inte att läsa. Den finns kvar som {damaged}."
        ) from error


def save_profile(profile: SavedProfile, path: Path) -> None:
    """Write to a new file first, so that an interruption never leaves half a profile."""
    path.parent.mkdir(exist_ok=True)
    new = path.with_suffix(".tmp")
    new.write_text(json.dumps(asdict(profile), ensure_ascii=False, indent=2), encoding="utf-8")
    new.replace(path)


def update_files(profile: SavedProfile) -> list[str]:
    """Read the files that are new or changed. Returns messages about what happened."""
    messages = []

    cv = Path(profile.cv_path)
    if not profile.cv_path:
        pass  # The website lets the student add other documents before the CV
    elif not cv.is_file():
        messages.append(f"Hittar inte {cv}. Använder CV:t som är sparat.")
    elif profile.cv is None or _hash(cv) != profile.cv.hash:
        try:
            profile.cv = SavedFile(read_cv(str(cv)), _hash(cv))
            messages.append(f"Läste {cv.name}")
        except CvError as error:
            messages.append(f"{error} Använder CV:t som är sparat.")

    if not profile.folder:
        return messages
    folder = Path(profile.folder)
    if not folder.is_dir():
        messages.append(f"Hittar inte mappen {folder}. Använder dokumenten som är sparade.")
        return messages

    files = {file.name: file for file in list_documents(folder, cv)}
    for name in [name for name in profile.documents if name not in files]:
        del profile.documents[name]
        messages.append(f"{name} finns inte kvar och används inte längre")
    profile.skipped = {name: h for name, h in profile.skipped.items() if name in files}

    for name, file in files.items():
        known = profile.documents.get(name)
        file_hash = _hash(file)
        if file_hash == (known.hash if known else profile.skipped.get(name)):
            continue
        profile.documents.pop(name, None)
        profile.skipped.pop(name, None)
        try:
            profile.documents[name] = SavedFile(read_cv(str(file)), file_hash)
            messages.append(f"Läste {name}")
        except CvError as error:
            profile.skipped[name] = file_hash
            messages.append(f"Hoppade över {name}: {error}")

    return messages


def valid_merits(profile: SavedProfile) -> list[Merit]:
    """Return the merits that still stand in a file, and those written by the student."""
    files = {remove_contact_details(name): file for name, file in profile.documents.items()}
    files["CV"] = profile.cv
    valid = []
    for merit in profile.merits:
        file = files.get(merit.source)
        if merit.source == BY_STUDENT or (
            file and (file.in_merits or has_quote(remove_contact_details(file.text), merit.quote))
        ):
            valid.append(merit)
    return valid


def remove_unusable_answers(
    profile: SavedProfile, questions: list[Question], today: date
) -> list[Question]:
    """Remove answers that are no longer valid or are about a period that has passed."""
    values = {}
    for question in questions:
        try:
            values[question.field] = question.parse(profile.answers[question.field])
        except (KeyError, ValueError):
            pass

    if values.get("available_to") and values["available_to"] < today:
        del values["available_to"]
        values.pop("available_from", None)

    removed = [q for q in questions if q.field in profile.answers and q.field not in values]
    for question in removed:
        del profile.answers[question.field]
    return removed


def build_profile(profile: SavedProfile, questions: list[Question]) -> Profile:
    # Without merits from a file, the AI has to read the files themselves
    has_list = any(merit.source != BY_STUDENT for merit in profile.merits)
    return Profile(
        cv_text=profile.cv.text,
        documents={name: file.text for name, file in profile.documents.items()},
        merits=profile.merits if has_list or profile.cv.in_merits else [],
        name=profile.name,
        **{q.field: q.parse(profile.answers[q.field]) for q in questions},
    )


def _hash(file: Path) -> str:
    """Return a fingerprint of the contents, empty if the file cannot be read."""
    try:
        return hashlib.sha256(file.read_bytes()).hexdigest()
    except OSError:
        return ""
