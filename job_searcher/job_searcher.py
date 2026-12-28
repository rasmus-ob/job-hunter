import requests

from core.models.job import Job


class JobSearcher:
    BASE_URL = "https://jobsearch.api.jobtechdev.se"
    PAGE_SIZE = 100
    MAX_OFFSET = 2000  # The API rejects higher values

    def search_jobs(
        self, municipalities: list[str], employment_types: list[str], query: str = ""
    ) -> list[Job]:
        """Search once per employment type and merge the results by job id."""
        jobs: dict[str, Job] = {}

        for employment_type in employment_types:
            params = {
                "municipality": municipalities,
                "employment-type": employment_type,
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
            response = requests.get(
                f"{self.BASE_URL}/search",
                params={**params, "limit": self.PAGE_SIZE, "offset": offset},
                timeout=20,
            )
            response.raise_for_status()
            hits = response.json().get("hits", [])

            jobs.extend(Job.from_payload(hit) for hit in hits)

            # A page that is not full is the last one
            if len(hits) < self.PAGE_SIZE:
                break

        return jobs
