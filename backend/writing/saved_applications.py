from dataclasses import dataclass
from pathlib import Path


@dataclass
class SavedApplication:
    """An application that save_application has written to a folder."""

    id: str
    folder: Path
    created: str  # For example "2027-01-02_103109"
    details: list[tuple[str, str]]  # Label and value, from annons.txt

    @property
    def title(self) -> str:
        return dict(self.details).get("Jobb", self.folder.name)

    @property
    def employer(self) -> str:
        return dict(self.details).get("Arbetsgivare", "")

    @property
    def letter(self) -> str:
        return (self.folder / "brev.txt").read_text(encoding="utf-8").strip()

    @property
    def cv_text(self) -> str:
        return (self.folder / "cv.txt").read_text(encoding="utf-8").strip()

    @property
    def cv_pdf(self) -> Path:
        return self.folder / "cv.pdf"

    def save_letter(self, text: str) -> None:
        """Write to a new file first, so that an interruption never leaves half a letter."""
        new = self.folder / "brev.tmp"
        new.write_text(text.strip() + "\n", encoding="utf-8")
        new.replace(self.folder / "brev.txt")


def list_applications(output: Path) -> list[SavedApplication]:
    """Return the finished applications, the latest first."""
    applications = []
    # The PDF is written last, so a folder without one is not finished
    for pdf in sorted(output.glob("*/*/cv.pdf"), reverse=True):
        folder = pdf.parent
        created, job_id = folder.parent.name, folder.name.rsplit("-", 1)[-1]
        try:
            lines = (folder / "annons.txt").read_text(encoding="utf-8").splitlines()
        except OSError:
            continue  # The student has removed or renamed it
        details = [tuple(line.split(": ", 1)) for line in lines if ": " in line]
        applications.append(SavedApplication(f"{created}-{job_id}", folder, created, details))
    return applications
