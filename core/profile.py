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
class Merit:
    """Something the student has done or knows, checked by the student."""

    kind: str
    text: str
    source: str  # The file where it stands, or BY_STUDENT
    quote: str = ""  # Where the file says so, empty if it was not found


BY_STUDENT = "du"  # Source of merits that the student has written


@dataclass
class RejectedJob:
    """A job that the student said no to in an earlier run."""

    title: str
    reason: str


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

    # Used instead of the CV and the documents. Empty if there is no list yet
    merits: list[Merit] = field(default_factory=list)
    name: str = ""

    # Choices from earlier runs
    chosen_jobs: list[str] = field(default_factory=list)  # Titles
    rejected_jobs: list[RejectedJob] = field(default_factory=list)
