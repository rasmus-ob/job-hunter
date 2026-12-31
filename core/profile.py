from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class JobType(Enum):
    """What the student is looking for."""

    SUMMER = "sommarjobb"
    EXTRA = "extrajobb"
    PART_TIME = "deltid"
    TEMPORARY = "vikariat"


@dataclass
class Profile:
    # From the CV file
    cv_text: str

    # Found in the student's files, or asked about
    municipalities: list[str]  # The first one is preferred
    job_types: list[JobType]
    available_from: date
    available_to: date | None  # None = no end date
    working_times: str  # Free text, for example "kvällar och helger"
    hours_per_week: int | None
    is_adult: bool
    preferred_jobs: str
    unwanted_jobs: str
    priorities: str  # What matters most in a job. This and the next two may be empty
    dream_job: str
    likes_and_dislikes: str  # From earlier jobs
    driving_licenses: list[str]  # Empty list = has no license
    has_car: bool
    studies: str
    graduation: str
    languages: list[str]

    # Other documents, such as letters and diplomas: file name -> text
    documents: dict[str, str] = field(default_factory=dict)
