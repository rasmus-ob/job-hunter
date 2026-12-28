
import pprint

import requests

from core.models.job import Job


class JobSearcher:
    BASE_URL = "https://jobsearch.api.jobtechdev.se"

    def search_all_jobs(self, query: str) -> list[Job]:
        limit = 100
        offset = 0

        url = f"{self.BASE_URL}/search"

        jobs: list[Job] = []

        while True:
            try:
                response = requests.get(
                    url,
                    params={
                        "q": query,
                        "limit": limit,
                        "offset": offset
                    },
                    timeout=20
                )

                response.raise_for_status()

                result = response.json()
                hits = result.get("hits", [])

                pprint.pprint(hits)

                # No more results
                if not hits:
                    break

                # Convert API data to Job objects
                for data in hits:
                    job = Job.from_payload(data)
                    jobs.append(job)

                print(f"Got {len(jobs)} jobs so far...")

                # Move to the next page
                offset += len(hits)

                # Stop when the last page is reached
                if len(hits) < limit:
                    break

            except requests.RequestException as e:
                return jobs

        return jobs
