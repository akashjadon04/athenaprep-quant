"""Isolated Vercel Python entry point. Only the challenge router is packaged."""

from pathlib import Path
import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

root = Path(__file__).resolve().parent.parent
if os.getenv("VERCEL") == "1":
    os.environ["MODEL_DIR"] = "/tmp/athena-models"
    os.environ["ATHENA_ON_DEMAND"] = "1"
else:
    os.environ["MODEL_DIR"] = str(root / "weights")
os.environ["CHALLENGE_REPORT"] = str(root / "public" / "challenges.json")
from app.portal import router

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def bounded(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or len(length) > 4 or int(length) > 256:
            return JSONResponse({"detail": "Invalid request size"}, 413)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Expected a method number as JSON."}, 415)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.include_router(router)

if os.environ.get("SERVE_REVIEWER") == "1":
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=root / "public", html=True), name="preview")
