from dataclasses import dataclass
from typing import Any, Self


def _labels(items: list[dict[str, Any]] | None) -> list[str]:
    """Pick out the readable names from a list of API objects."""
    return [item["label"] for item in items or [] if item.get("label")]


@dataclass
class JobRequirements:
    education: list[str]
    education_level: list[str]
    languages: list[str]
    skills: list[str]
    work_experiences: list[str]

    @classmethod
    def from_payload(cls, payload: dict[str, Any] | None) -> Self:
        payload = payload or {}

        return cls(
            education=_labels(payload.get("education")),
            education_level=_labels(payload.get("education_level")),
            languages=_labels(payload.get("languages")),
            skills=_labels(payload.get("skills")),
            work_experiences=_labels(payload.get("work_experiences")),
        )


@dataclass
class Job:
    id: str
    title: str
    employer: str
    description: str
    occupation_field: str  # For example "Data/IT"
    municipality: str
    municipalities: list[str]  # An ad can have several workplaces
    region: str
    employment_type: str
    working_hours_type: str
    duration: str  # For example "Tills vidare"
    application_deadline: str
    webpage_url: str
    application_email: str
    application_url: str
    experience_required: bool | None  # None = not stated in the ad
    driving_license_required: bool | None
    driving_licenses: list[str]  # Often empty even when a license is required
    must_have: JobRequirements
    nice_to_have: JobRequirements
    employer_url: str = ""  # The employer's own website

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        description = payload.get("description") or {}
        workplace = payload.get("workplace_address") or {}
        employer = payload.get("employer") or {}
        application = payload.get("application_details") or {}

        return cls(
            id=payload.get("id") or "",
            title=payload.get("headline") or "",
            employer=employer.get("name") or "",
            description=description.get("text") or "",
            occupation_field=(payload.get("occupation_field") or {}).get("label") or "",
            municipality=workplace.get("municipality") or "",
            municipalities=[
                address["municipality"]
                for address in payload.get("workplace_addresses") or []
                if address.get("municipality")
            ],
            region=workplace.get("region") or "",
            employment_type=(payload.get("employment_type") or {}).get("label") or "",
            working_hours_type=(payload.get("working_hours_type") or {}).get("label") or "",
            duration=(payload.get("duration") or {}).get("label") or "",
            application_deadline=payload.get("application_deadline") or "",
            webpage_url=payload.get("webpage_url") or "",
            application_email=application.get("email") or "",
            application_url=application.get("url") or "",
            experience_required=payload.get("experience_required"),
            driving_license_required=payload.get("driving_license_required"),
            driving_licenses=_labels(payload.get("driving_license")),
            must_have=JobRequirements.from_payload(payload.get("must_have")),
            nice_to_have=JobRequirements.from_payload(payload.get("nice_to_have")),
            employer_url=employer.get("url") or "",
        )
