"""Work that takes minutes runs in the background, and the website asks how far it has come."""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock, Thread
from typing import Literal

import requests
from fastapi import HTTPException

from applicant.saved_profile import ProfileError
from core.ai import AiError
from matching.job_memory import MemoryFileError


class TaskError(Exception):
    """The work cannot be done. The message can be shown to the user."""


class TaskBusyError(Exception):
    """Something else is already running."""


@dataclass
class Task:
    kind: Literal["none", "read", "search", "applications"] = "none"
    state: Literal["idle", "running", "done", "failed"] = "idle"
    step: str = ""  # What is happening now, to show to the user
    done: int = 0
    total: int = 0  # 0 = not known
    messages: list[str] = field(default_factory=list)  # Worth knowing when it is finished
    error: str = ""

    def next_step(self, step: str, total: int = 0) -> None:
        self.step, self.done, self.total = step, 0, total

    def set_done(self, done: int) -> None:
        self.done = done


class TaskRunner:
    """Runs one task at a time, so that a double click never pays Claude twice."""

    def __init__(self):
        self.current = Task()
        self._lock = Lock()

    def start(self, kind: str, work: Callable[[Task], None]) -> Task:
        """Start the work and return at once. Raises TaskBusyError if something is running."""
        with self._lock:
            if self.current.state == "running":
                raise TaskBusyError
            self.current = task = Task(kind=kind, state="running", step="Startar")
        # A daemon thread does not stop the server from closing
        Thread(target=self._run, args=(task, work), daemon=True).start()
        return task

    def _run(self, task: Task, work: Callable[[Task], None]) -> None:
        try:
            work(task)
        except (TaskError, AiError, ProfileError, MemoryFileError) as error:
            task.error = str(error)
        except requests.RequestException:
            task.error = "Kunde inte hämta från Arbetsförmedlingen."
        except Exception:
            logging.exception("The task %s failed", task.kind)
            task.error = "Något gick fel. Mer information finns i serverns fönster."
        # Last, so that nobody sees a finished task without its error
        task.state = "failed" if task.error else "done"


tasks = TaskRunner()  # Shared by all addresses, so that only one task runs at a time


def start_task(kind: str, work: Callable[[Task], None]) -> Task:
    """Start the work, or tell the website that something else is running."""
    try:
        return tasks.start(kind, work)
    except TaskBusyError:
        raise HTTPException(409, "Något annat pågår redan. Vänta tills det är klart.") from None
