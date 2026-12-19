"""Measure a full Hard mix on an isolated local desk. Does not approve items."""

import argparse
import json
import time
import uuid
import os
from collections import Counter
from pathlib import Path

import httpx


def run(client, path, batch=None):
    if path.exists() and batch is None:
        raise FileExistsError(path)

    def get(endpoint):
        return client.get(endpoint).raise_for_status().json()

    if batch is None:
        initial = get("desk")
        assert not any(
            s["status"] in {"queued", "running"}
            for r in initial["runs"]
            for s in r["slots"]
        )
        cfg = dict(
            key=str(uuid.uuid4()),
            grid=[0, 0, 16] * 3,
            model="athena:4b",
            mode="Rerank",
            focus="Regional trade, public infrastructure and logistics",
        )
        started = time.time()
        batch = client.post("batches", json=cfg).raise_for_status().json()["id"]
        report = dict(
            batch=batch,
            started=started,
            initial=len(initial["questions"]),
            config=cfg,
            poll_errors=[],
            peak=0,
            rows=[],
        )
    else:
        report = json.loads(path.read_text())
        assert batch == report["batch"]

    def save():
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        tmp.replace(path)

    save()
    while time.time() - report["started"] < 3600:
        try:
            desk = get("desk")
        except httpx.HTTPError as exc:
            report["poll_errors"].append(str(exc))
            save()
            time.sleep(2)
            continue
        slots = next(b for b in desk["runs"] if b["id"] == batch)["slots"]
        count = Counter(s["status"] for s in slots)
        report["peak"] = max(report["peak"], count["running"])
        if report.get("progress") != count:
            report.update(
                progress=dict(count),
                seconds=round(time.time() - report["started"], 2),
                slots=slots,
            )
            print(batch, report["seconds"], dict(count), flush=True)
            save()
        if count["failed"] + count["done"] == 48:
            break
        time.sleep(2)
    else:
        raise TimeoutError("Batch did not complete in an hour")
    ids = {r["id"] for r in slots}
    results = []
    for q in desk["questions"][: len(desk["questions"]) - report["initial"]]:
        item = get(f"items/{q['id']}")
        if item["slot_id"] not in ids:
            continue
        row = {
            k: item[k]
            for k in (
                "id",
                "slot_id",
                "stem",
                "level",
                "level_reason",
                "topic",
                "variant",
                "skill",
                "rule",
                "unit",
                "digest",
                "status",
                "steps",
                "key",
                "options",
            )
        }
        row.update(
            flags=item["checks"]["flags"],
            witnesses=item["checks"]["witnesses"],
            tokens=[item["trace"][k]["tokens"] for k in ("writer", "reader")],
        )
        row["verified"] = (
            row["witnesses"] == [row["options"][row["key"]]]
            and not row["flags"]
            and row["status"] == "review"
        )
        results.append(row)
    report.update(
        rows=results,
        levels=dict(Counter(r["level"] for r in results)),
        topics=dict(Counter(r["topic"] for r in results)),
        distinct=len({r["stem"] for r in results}),
        verified=sum(r["verified"] for r in results),
        calls=sum(n > 0 for r in results for n in r["tokens"]),
    )
    save()
    print({k: v for k, v in report.items() if k not in ("rows", "slots")})
    assert (
        len(results) == 48
        and report["levels"] == {"Hard": 48}
        and report["calls"] == 96
        and report["peak"] == 2
        and not report["poll_errors"]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    parser.add_argument("path", type=Path)
    parser.add_argument("--resume", type=int)
    args = parser.parse_args()
    args.path.parent.mkdir(exist_ok=True, parents=True)
    with httpx.Client(
        base_url=f"http://127.0.0.1:{args.port}/api/",
        timeout=60,
        trust_env=False,
        headers={"X-Athena": "desk", "X-Workspace-Key": os.getenv("REVIEWER_KEY", "")},
    ) as client:
        run(client, args.path, args.resume)
