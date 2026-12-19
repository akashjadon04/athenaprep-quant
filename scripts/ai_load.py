"""End-to-end local-only inference workload. No retries by the load client."""

import argparse
import asyncio
import json
import os
import time
import uuid
from math import ceil
from pathlib import Path
from statistics import median

import httpx

# New prompts, each requiring a numerical response. Keys are checked after requests finish.
PROMPTS = [
    "Two angles of a triangle are 52 and 61 degrees. Ask for the third angle in degrees.",
    "A package weighs 4500 grams including 250 grams of wrapping. Ask for the net weight of the contents in grams.",
    "A school buys 32 identical chairs for 14400 rupees in total. Ask for the cost of one chair in rupees.",
    "A regular hexagon has side length 19 metres. Ask for the perimeter in metres.",
]


async def load(args):
    path = Path(args.output)
    if path.exists():
        raise ValueError("Use a fresh file for each run")
    headers = {"X-Workspace-Key": os.getenv("REVIEWER_KEY", ""), "X-Athena": "desk"}
    async with httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{args.port}/api/",
        headers=headers,
        trust_env=False,
        timeout=900,
    ) as client:

        async def get(p):
            return (await client.get(p)).raise_for_status().json()

        async def submit(p, data):
            return (await client.post(p, json=data)).raise_for_status().json()

        assert args.model in (await get("models"))["models"]
        before = {r["id"] for r in (await get("desk"))["questions"]}
        t0 = time.monotonic()

        def elapsed():
            return round(time.monotonic() - t0, 3)

        report = {
            "port": args.port,
            "model": args.model,
            "kind": args.kind,
            "started": time.time(),
            "poll_errors": [],
            "rows": [],
        }

        def save():
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(report, indent=2) + "\n")
            tmp.replace(path)

        def summary():
            rows = report["rows"]
            times = sorted(
                r["finished"] - r["start"] for r in rows if r.get("transport_ok")
            )
            report.update(
                complete=sum(bool(r.get("transport_ok")) for r in rows),
                verified=sum(bool(r.get("valid")) for r in rows),
                seconds=elapsed(),
                p50=round(median(times), 2) if times else None,
                p95=round(times[ceil(0.95 * len(times)) - 1], 2) if times else None,
            )
            save()
            print({k: v for k, v in report.items() if k != "rows"})
            assert report["complete"] == len(rows) and not report["poll_errors"]

        if args.kind == "preview":

            async def preview(text):
                row = {"brief": text, "start": elapsed()}
                report["rows"].append(row)
                try:
                    ans = await submit("transfer", {"brief": text, "model": args.model})
                    row.update(finished=elapsed(), transport_ok=True, result=ans)
                except (httpx.HTTPError, ValueError, KeyError) as exc:
                    row.update(finished=elapsed(), error=str(exc))
                save()

            await asyncio.gather(*(preview(t) for t in PROMPTS))
            calls = []
            for r, target in zip(
                report["rows"], [180 - 52 - 61, 4500 - 250, 14400 // 32, 6 * 19]
            ):
                x = r.get("result")
                if not x:
                    continue
                raw = x["inference"]["calls"]
                calls.extend(raw)
                r["valid"] = (
                    len(x["options"]) == len(set(x["options"])) == 4
                    and x["answer"]
                    == x["reader"]["answer"]
                    == x["options"][x["key"]]
                    == target
                    and not x["flags"]
                    and all(a["tokens"] > 0 for a in raw)
                )
            report["overlap"] = max(
                (
                    sum(a["started"] <= b["started"] < a["finished"] for a in calls)
                    for b in calls
                ),
                default=0,
            )
            report["generated_tokens"] = sum(x["tokens"] for x in calls)
            report["calls"] = len(calls)
            assert {r["id"] for r in (await get("desk"))["questions"]} == before
            summary()
            assert report["overlap"] >= 2 and len(
                {r["result"]["stem"] for r in report["rows"]}
            ) == len(PROMPTS)
            return

        async def enqueue(i):
            cfg = {
                "grid": [int(j == i // 2) for j in range(9)],
                "model": args.model,
                "mode": "Rerank",
                "skill": i,
                "variant": i % 2,
                "focus": "Local transport and retail",
                "key": str(uuid.uuid4()),
            }
            row = {"start": elapsed(), "skill": i}
            report["rows"].append(row)
            try:
                job = await submit("batches", cfg)
                row.update(batch=job["id"], accepted=elapsed())
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                row["error"] = str(exc)

        await asyncio.gather(*(enqueue(i) for i in (0, 2, 4, 6, 8, 10, 12, 14)))
        save()
        jobs = {r["batch"]: r for r in report["rows"] if "batch" in r}
        tracked = set()
        report["peak_running"] = 0
        report["polls"] = 0
        while elapsed() < 1200 and len(tracked) < len(jobs):
            await asyncio.sleep(0.55)
            try:
                d = await get("desk")
                report["polls"] += 1
                current = {r["id"]: r["slots"][0] for r in d["runs"] if r["id"] in jobs}
                report["peak_running"] = max(
                    report["peak_running"],
                    sum(r["status"] == "running" for r in current.values()),
                )
                for batch, slot in current.items():
                    row = jobs[batch]
                    if slot["status"] == "running":
                        row.setdefault("first_running", elapsed())
                    if slot["status"] in ("done", "failed") and batch not in tracked:
                        tracked.add(batch)
                        row.update(
                            finished=elapsed(),
                            slot=slot["id"],
                            attempts=slot["attempt"],
                            state=slot["status"],
                        )
                        if slot["error"]:
                            row["error"] = slot["error"]
                        save()
            except httpx.HTTPError as exc:
                report["poll_errors"].append(str(exc))
        by_slot = {r.get("slot"): r for r in report["rows"]}
        after = await get("desk")
        for q in after["questions"]:
            if q["id"] in before:
                continue
            item = await get("items/" + str(q["id"]))
            r = by_slot.get(item["slot_id"])
            if not r:
                continue
            trace = item["trace"]
            r.update(
                item=q["id"],
                digest=item["digest"],
                status=q["status"],
                flags=item["checks"]["flags"],
                model_digest=trace["digest"],
                seconds={k: trace[k]["seconds"] for k in ("writer", "reader")},
                tokens={k: trace[k]["tokens"] for k in ("writer", "reader")},
            )
            r["transport_ok"] = (
                item["rule"] == r["skill"]
                and item["model"] == args.model
                and all(
                    trace[k]["response"] and trace[k]["tokens"] > 0
                    for k in ("writer", "reader")
                )
            )
            r["valid"] = bool(
                r["transport_ok"]
                and item["checks"]["witnesses"] == [item["options"][item["key"]]]
                and not item["checks"]["flags"]
            )
        report["growth"] = len(after["questions"]) - len(before)
        summary()
        assert (
            len(jobs)
            == report["growth"]
            == len({r["digest"] for r in jobs.values()})
            == 8
            and report["peak_running"] >= 2
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", type=int)
    p.add_argument("kind", choices=("preview", "queue"))
    p.add_argument("output")
    p.add_argument("--model", choices=("athena:4b", "athena:9b"), default="athena:9b")
    asyncio.run(load(p.parse_args()))
