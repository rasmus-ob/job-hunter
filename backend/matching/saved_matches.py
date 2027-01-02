import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from core.models.job import Job, JobRequirements
from matching.rank import Match, Requirement


def load_matches(path: Path, today: date) -> list[Match]:
    """Return the judged jobs from earlier runs, without ads that have closed.

    A damaged file gives an empty list. The jobs are then judged again, so nothing is lost.
    """
    if not path.exists():
        return []
    try:
        matches = [_to_match(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    except (ValueError, KeyError, TypeError, AttributeError):
        return []
    return [
        match
        for match in matches
        if not match.job.application_deadline
        or match.job.application_deadline[:10] >= today.isoformat()
    ]


def save_matches(matches: list[Match], path: Path) -> None:
    """Write to a new file first, so that an interruption never leaves half a file."""
    path.parent.mkdir(exist_ok=True)
    new = path.with_suffix(".tmp")
    data = [asdict(match) for match in matches]
    new.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    new.replace(path)


def _to_match(item: dict) -> Match:
    job = item["job"]
    for name in ("must_have", "nice_to_have"):
        job[name] = JobRequirements(**job[name])
    item["job"] = Job(**job)
    item["requirements"] = [Requirement(**requirement) for requirement in item["requirements"]]
    return Match(**item)
