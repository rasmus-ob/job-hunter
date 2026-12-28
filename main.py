import requests

from job_searcher.job_searcher import JobSearcher


class JobHunter:
    # Codes from JobTech Taxonomy
    MUNICIPALITY = "dJbx_FWY_tK6"  # Sundsvall
    EMPLOYMENT_TYPES = [
        "Jh8f_q9J_pbJ",  # Summer job
        "1paU_aCR_nGn",  # On-demand employment
    ]

    def __init__(self):
        self.job_searcher = JobSearcher()

    def run(self):
        print("Starting job search...")

        try:
            jobs = self.job_searcher.search_jobs(self.MUNICIPALITY, self.EMPLOYMENT_TYPES)
        except requests.RequestException as error:
            print(f"Could not fetch jobs: {error}")
            return

        for job in jobs:
            print(f"- {job.title} | {job.employer} | {job.municipality} | {job.employment_type}")

        print(f"Total jobs found: {len(jobs)}")


if __name__ == "__main__":
    JobHunter().run()
