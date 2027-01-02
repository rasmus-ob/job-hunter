"""The API for the website. Start it from job-hunter/ with:

.venv/bin/uvicorn --app-dir backend api.app:app
"""

from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from api import jobs, profile
from applicant.saved_profile import ProfileError
from matching.job_memory import MemoryFileError

LOCAL = ["localhost", "127.0.0.1"]

load_dotenv()
app = FastAPI(title="Job Hunter")
app.include_router(jobs.router)
app.include_router(profile.router)


@app.middleware("http")
async def only_from_this_computer(request: Request, call_next):
    """There is no login, so stop other websites from using the API through the browser."""
    origin = request.headers.get("origin")
    if origin and urlparse(origin).hostname not in LOCAL:
        return JSONResponse({"detail": "Inte tillåtet."}, status_code=403)
    return await call_next(request)


# Stops websites that pretend that their own address is this computer
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL)


@app.exception_handler(MemoryFileError)
@app.exception_handler(ProfileError)
def damaged_file(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=500)
