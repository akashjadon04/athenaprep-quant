"""Assemble a service with a fixed allowlist. Never deploy the development repo."""

import argparse
import shutil
from pathlib import Path


def prepare(*, hosted=False):
    root = Path("site")
    for part in ("app", "public"):
        (root / part).mkdir(parents=True, exist_ok=True)
    if not hosted:
        from app.compact import FILES, check, folder

        (root / "weights/compact").mkdir(parents=True, exist_ok=True)
        for name in FILES:
            check(folder() / name)
            shutil.copyfile(folder() / name, root / "weights/compact" / name)
    for name in (
        "__init__",
        "compact",
        "challenge",
        "exam_check",
        "solution_check",
        "portal",
    ):
        shutil.copyfile(f"app/{name}.py", root / f"app/{name}.py")
    for name in (
        "Overview.png",
        "Third-party-notices.txt",
        "AthenaPrep-Submission.pdf",
        "AthenaPrep-Submission.mp4",
        "AthenaPrep-24-Verified.pdf",
        "sample-question-paper.html",
        "sample-answer-booklet.html",
        "sample-question-paper.pdf",
        "sample-answer-booklet.pdf",
        "examples.json",
        "qualification.json",
        "hard.json",
        "challenges.json",
        "confirm.json",
    ):
        shutil.copyfile(Path("docs") / name, root / "public" / name)
    public = root / "public"
    shutil.copyfile("docs/index.html", public / "review.html")
    index = Path("web/dist/index.html").read_text()
    assert "<head>" in index
    (public / "index.html").write_text(
        index.replace("<head>", '<head><meta name="athena-hosted" content="true" />')
    )
    for directory in (Path("web/dist/assets"), Path("docs/studio-data")):
        target = public / directory.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(directory, target)
    assets = root / "public/interactive"
    assets.mkdir(exist_ok=True)
    keep = set()
    for asset in Path("docs/interactive").iterdir():
        if asset.is_file() and asset.suffix in {".js", ".css", ".woff", ".woff2"}:
            shutil.copyfile(asset, assets / asset.name)
            keep.add(asset.name)
    for stale in assets.glob("index-*"):
        if stale.name not in keep and stale.suffix in {".css", ".js"}:
            stale.unlink()
    print("Prepared the public studio and challenge API.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--hosted", action="store_true", help="Load model weights on demand in Vercel."
    )
    prepare(hosted=parser.parse_args().hosted)
