"""Public challenge surface. No workspace access, unbounded prompts or API secrets."""

from collections import deque
from pathlib import Path
from threading import BoundedSemaphore, Lock
import time
import json
import os

from fastapi import Request, HTTPException, APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .challenge import SKILLS, generate, signature
from .compact import folder, FILES, install
from .solution_check import check

router = APIRouter()
_lane = BoundedSemaphore(1)
_recent = deque(maxlen=256)
_requests = deque(maxlen=24)
_guard = Lock()


class ChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: int = Field(ge=0, lt=len(SKILLS), strict=True)


@router.get("/api/challenge")
def challenge_profile():
    base = Path(os.getenv("CHALLENGE_REPORT", "data/challenge_run/report.json"))
    study = json.loads(base.read_text()) if base.exists() else None
    return dict(
        on_demand=os.getenv("ATHENA_ON_DEMAND") == "1",
        ready=all((folder() / f).is_file() for f in FILES),
        methods=SKILLS,
        study=study,
    )


@router.post("/api/challenge")
def question(body: ChallengeRequest, request: Request):
    if request.headers.get("X-Athena") != "desk":
        raise HTTPException(403, "Open the challenge from this site.")
    with _guard:
        now = time.monotonic()
        if len(_requests) == _requests.maxlen and now - _requests[0] < 60:
            raise HTTPException(
                429, "The local writer is cooling down. Try again in a minute."
            )
        _requests.append(now)
    if not _lane.acquire(blocking=False):
        raise HTTPException(
            429, "The writer is busy. Try again after the current draft."
        )
    try:
        if os.getenv("ATHENA_ON_DEMAND") == "1" and not all(
            (folder() / f).is_file() for f in FILES
        ):
            # One approved request at a time can populate this server's cache.
            try:
                install()
            except (ValueError, OSError) as err:
                raise HTTPException(
                    503,
                    "Server model setup failed. Try again or explore the recorded set.",
                ) from err
        q = generate(body.method, used=set(_recent))
        check(q)
        _recent.append(signature(q["stem"]))
        return q
    except FileNotFoundError as err:
        raise HTTPException(503, "The server model has not been provisioned.") from err
    except (ValueError, ArithmeticError, RuntimeError) as err:
        raise HTTPException(
            503, "The draft could not be verified. No item returned."
        ) from err
    finally:
        _lane.release()
