from job_searcher.job_searcher import JobSearcher


class JobHunter:
    JOB_QUERY = "Sundsvalls It support"
        
    def __init__(self):
        self.job_searcher = JobSearcher()        
    
    def run(self):
        print("Starting job search...")

        jobs = self.job_searcher.search_all_jobs(self.JOB_QUERY)

        print(jobs)

        print(f"Total jobs found: {len(jobs)}")

if __name__ == "__main__":
    JobHunter().run()