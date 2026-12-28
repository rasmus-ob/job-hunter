
from dataclasses import dataclass
from typing import Any, Self

@dataclass
class JobMustHave:
    education: list[str]
    education_level: list[str]
    languages: list[str]
    skills: list[str]
    work_experiences: list[dict]

@dataclass
class JobNiceToHave:
    education: list[str]
    education_level: list[str]
    languages: list[str]
    skills: list[str]

@dataclass
class Job:
    id: str
    title: str
    employer: str
    description: str
    municipality: str
    region: str
    employment_type: str
    working_hours_type: str
    application_deadline: str
    webpage_url: str
    application_email: str
    application_url: str
    exprience_requried: bool
    driving_licensed_required: bool
    must_have: 
    nice_to_have: 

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
            municipality=workplace.get("municipality") or "",
            region=workplace.get("region") or "",
            employment_type=(payload.get("employment_type") or {}).get("label") or "",
            working_hours_type=(payload.get("working_hours_type") or {}).get("label") or "",
            application_deadline=payload.get("application_deadline") or "",
            webpage_url=payload.get("webpage_url") or "",
            application_email=application.get("email") or "",
            application_url=application.get("url") or "",
        )
