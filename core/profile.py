from dataclasses import dataclass
from datetime import date
from enum import Enum


class JobType(Enum):
    """Employment types, with their codes from JobTech Taxonomy."""

    SUMMER = "Jh8f_q9J_pbJ"
    EXTRA = "1paU_aCR_nGn"


@dataclass
class Profile:
    # From the CV file
    cv_text: str

    # Always asked
    municipalities: list[str]  # The first one is preferred
    job_types: list[JobType]
    available_from: date
    available_to: date | None  # None = no end date
    working_times: str  # Free text, for example "kvällar och helger"
    hours_per_week: int | None
    is_adult: bool
    preferred_jobs: str
    unwanted_jobs: str

    # Asked only if the CV does not give the answer. None = not known yet
    driving_licenses: list[str] | None = None  # Empty list = has no license
    has_car: bool | None = None
    studies: str | None = None
    graduation: str | None = None
    languages: list[str] | None = None

    def missing_fields(self) -> list[str]:
        """Return the names of the fields that still have to be asked about."""
        optional = ["driving_licenses", "has_car", "studies", "graduation", "languages"]
        return [name for name in optional if getattr(self, name) is None]
