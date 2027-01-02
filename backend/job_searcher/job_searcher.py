import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from core.models.job import Job
from core.profile import JobType

# How to find each kind of job. The codes come from JobTech Taxonomy
SEARCHES = {
    # Summer jobs and seasonal jobs
    JobType.SUMMER: {"employment-type": ["Jh8f_q9J_pbJ", "EBhX_Qm2_8eX"]},
    # When needed
    JobType.EXTRA: {"employment-type": ["1paU_aCR_nGn"]},
    # Part time, no matter the type of employment
    JobType.PART_TIME: {"worktime-extent": ["947z_JGS_Uk2"]},
    # Few ads use the type for substitutes. Most say that the job is for a limited time
    JobType.TEMPORARY: {"employment-type": ["gro4_cWF_6D7", "sTu5_NBQ_udq"]},
}


class JobSearcher:
    BASE_URL = "https://jobsearch.api.jobtechdev.se"
    PAGE_SIZE = 100
    MAX_OFFSET = 2000  # The API rejects higher values

    def __init__(self):
        # Try again after short network problems, waiting a little longer each time
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[502, 503, 504])
        self.session = requests.Session()
        self.session.mount("https://", HTTPAdapter(max_retries=retry))

    def search_jobs(
        self, municipalities: list[str], job_types: list[JobType], query: str = ""
    ) -> list[Job]:
        """Search once per job type and merge the results by job id."""
        jobs: dict[str, Job] = {}

        for job_type in job_types:
            params = {
                "municipality": municipalities,
                **SEARCHES[job_type],
                "sort": "pubdate-desc",
            }
            if query:
                params["q"] = query

            for job in self._fetch_all(params):
                jobs[job.id] = job

        return list(jobs.values())

    def _fetch_all(self, params: dict[str, str | list[str]]) -> list[Job]:
        """Fetch every page of one search. Raises requests.RequestException on failure."""
        jobs: list[Job] = []

        for offset in range(0, self.MAX_OFFSET + 1, self.PAGE_SIZE):
            response = self.session.get(
                f"{self.BASE_URL}/search",
                params={**params, "limit": self.PAGE_SIZE, "offset": offset},
                timeout=(5, 20),  # Seconds to connect, and to wait for an answer
            )
            response.raise_for_status()
            hits = response.json().get("hits", [])

            jobs.extend(Job.from_payload(hit) for hit in hits)

            # A page that is not full is the last one
            if len(hits) < self.PAGE_SIZE:
                break

        return jobs
