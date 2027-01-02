"""Writes applications in the background, one at a time, while the student goes on choosing."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from queue import Queue
from threading import Lock, Thread
from typing import Literal

from api.task import run_safely


@dataclass
class Writing:
    """An application that is being written, or how it ended."""

    job_id: str
    title: str
    state: Literal["waiting", "writing", "done", "failed"] = "waiting"
    error: str = ""


class Writer:
    """A queue of applications. It is forgotten when the server stops.

    Nothing is lost then, since a job is not remembered as chosen until its application is saved.
    """

    def __init__(self):
        self._writings: dict[str, Writing] = {}
        self._queue: Queue[tuple[Writing, Callable[[], None]]] = Queue()
        self._lock = Lock()
        self._started = False

    def add(self, job_id: str, title: str, work: Callable[[], None]) -> None:
        """Put an application last in the queue. Does nothing if the job is already there."""
        with self._lock:
            known = self._writings.pop(job_id, None)
            if known and known.state != "failed":
                self._writings[job_id] = known
                return
            self._writings[job_id] = writing = Writing(job_id, title)
            self._queue.put((writing, work))
            if not self._started:
                # A daemon thread does not stop the server from closing
                Thread(target=self._run, daemon=True).start()
                self._started = True

    def all(self) -> list[Writing]:
        with self._lock:
            return [replace(writing) for writing in self._writings.values()]

    def _run(self) -> None:
        while True:
            writing, work = self._queue.get()
            writing.state = "writing"
            writing.error = run_safely("application", work)
            # Last, so that nobody sees a failure without its error
            writing.state = "failed" if writing.error else "done"
