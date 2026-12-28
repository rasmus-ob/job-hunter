from datetime import date

from core.models.job import Job
from core.profile import Profile

LIGHT_LICENSES = {"AM", "A1", "A2", "A"}  # Moped and motorcycle


def filter_jobs(jobs: list[Job], profile: Profile, today: date) -> list[Job]:
    """Return the jobs that are not clearly impossible for the student."""
    return [job for job in jobs if rejection_reason(job, profile, today) is None]


def rejection_reason(job: Job, profile: Profile, today: date) -> str | None:
    """Return why the job does not fit, or None if it should be kept."""
    if job.application_deadline and date.fromisoformat(job.application_deadline[:10]) < today:
        return "sista ansökningsdag har gått ut"

    if job.municipalities and not set(job.municipalities) & set(profile.municipalities):
        return "fel ort"

    if job.driving_license_required and not has_license(job, profile):
        return "körkort saknas"

    return None


def has_license(job: Job, profile: Profile) -> bool:
    if profile.driving_licenses is None:  # Not known, so do not reject
        return True

    owned = set(profile.driving_licenses)
    owned |= {name.removesuffix("E") for name in owned}  # CE also covers C
    if owned - LIGHT_LICENSES:
        owned.add("B")  # All car, truck and bus licenses include B

    # Many ads require a license without saying which one. Assume B
    accepted = set(job.driving_licenses) or {"B"}
    return bool(owned & accepted)
