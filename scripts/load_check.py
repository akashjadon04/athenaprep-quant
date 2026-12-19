"""Run a bounded, local-only workload on a disposable AthenaPrep installation."""

import asyncio
from collections import Counter
import json
import math
import os
import sys
import time
import uuid
from pathlib import Path

import httpx


def metrics(rows, elapsed):
    s = sorted(r[1] for r in rows)
    percentile = lambda p: round(s[math.ceil(len(s) * p) - 1], 1)
    return dict(
        requests=len(s),
        errors=sum(not x[0] for x in rows),
        seconds=round(elapsed, 3),
        rps=round(len(s) / elapsed, 1),
        p50=percentile(0.5),
        p95=percentile(0.95),
        p99=percentile(0.99),
        max=round(max(s), 1),
    )


async def run(port, out, extended):
    headers = {"X-Athena": "desk", "X-Workspace-Key": os.getenv("REVIEWER_KEY", "")}
    failures = Counter()
    pool = int(os.getenv("LOAD_KEEPALIVE", "24"))
    async with httpx.AsyncClient(
        limits=httpx.Limits(max_keepalive_connections=pool, max_connections=32),
        base_url=f"http://127.0.0.1:{port}/api/",
        timeout=30,
        trust_env=False,
        headers=headers,
    ) as c:
        desk = (await c.get("desk")).raise_for_status().json()
        ids = [r["id"] for r in desk["questions"]]
        assert len(ids) >= 36

        async def hit(idx):
            n = idx % 10
            t = time.perf_counter()
            try:
                if n < 3:
                    r = await c.get("desk")
                    valid = len(r.json()["questions"]) >= 36
                elif n == 3:
                    r = await c.get("evaluation")
                    valid = len(r.json()["first"]) == 36
                elif n == 4:
                    r = await c.get("samples")
                    valid = len(r.json()) == 24
                elif extended and n == 5:
                    r = await c.post(
                        "workbench", json={"record": idx % 36, "fault": "wrong_key"}
                    )
                    valid = "Wrong key" in r.json()["checks"]["flags"]
                elif extended and n == 6:
                    r = await c.post(
                        "practice/score",
                        json={"answers": [{"record": idx % 36, "answer": idx % 4}]},
                    )
                    valid = len(r.json()["items"]) == 1
                else:
                    qid = ids[(idx * 7) % len(ids)]
                    r = await c.get(f"items/{qid}")
                    valid = r.json()["id"] == qid
                ok = valid and r.status_code == 200
                if not ok:
                    failures[f"{r.status_code} {r.url.path} invalid response"] += 1
            except Exception as exc:
                failures[type(exc).__name__ + " " + str(exc)[:80]] += 1
                ok = False
            return ok, (time.perf_counter() - t) * 1000

        result = dict(
            port=port,
            bank=len(ids),
            keepalive=pool,
            failures=failures,
            extended=extended,
            profiles=[],
            clock="milliseconds, end to end, including JSON verification",
        )

        def save():
            out.write_text(json.dumps(result, indent=2) + "\n")

        for i in range(10):
            assert (await hit(i))[0], i
        if "--sustain" in sys.argv:
            started = time.perf_counter()

            async def sustain(j):
                samples = []
                while time.perf_counter() - started < 60:
                    samples.append(await hit(j + 24 * len(samples)))
                return samples

            groups = await asyncio.gather(*(sustain(j) for j in range(24)))
            profile = dict(
                concurrency=24,
                **metrics(
                    [v for g in groups for v in g], time.perf_counter() - started
                ),
            )
            result["profiles"].append(profile)
            save()
            print(profile)
            assert not profile["errors"]
            return
        for concurrency, count in [(1, 60), (8, 240), (24, 480)]:

            async def lane(j):
                return [await hit(k) for k in range(j, count, concurrency)]

            start = time.perf_counter()
            sets = await asyncio.gather(*(lane(j) for j in range(concurrency)))
            report = dict(
                concurrency=concurrency,
                **metrics([x for t in sets for x in t], time.perf_counter() - start),
            )
            result["profiles"].append(report)
            print(report, flush=True)
            save()
        if extended:
            # Identical concurrent retries must cause one live slot, not sixteen.
            request = dict(
                key=str(uuid.uuid4()),
                model="athena:4b",
                mode="Rerank",
                grid=[0, 0, 1, 0, 0, 0, 0, 0, 0],
                skill=4,
                variant=1,
                focus="Delivery routes",
            )
            start = time.perf_counter()
            responses = await asyncio.gather(
                *(c.post("batches", json=request) for i in range(16))
            )
            batches = {res.raise_for_status().json()["id"] for res in responses}
            assert len(batches) == 1
            batch = batches.pop()
            during = []
            for n in range(600):
                d = (await c.get("desk")).raise_for_status().json()
                slots = next(r for r in d["runs"] if r["id"] == batch)["slots"]
                assert len(slots) == 1
                if slots[0]["status"] in ("done", "failed"):
                    break
                during.extend(
                    await asyncio.gather(*(hit(n * 10 + i) for i in range(10)))
                )
                await asyncio.sleep(0.35)
            assert (
                slots[0]["status"] == "done" and len(d["questions"]) == len(ids) + 1
            ), slots
            q = (
                (await c.get("items/" + str(d["questions"][0]["id"])))
                .raise_for_status()
                .json()
            )
            assert (
                q["pipeline"] == 2
                and q["trace"]["writer"]["response"]
                and q["trace"]["reader"]["response"]
            )
            result["writes"] = dict(
                retries=16,
                batches=1,
                completed=1,
                model=q["model"],
                seconds=round(time.perf_counter() - start, 2),
                status=q["status"],
                proof=q["checks"]["witnesses"],
                digest=q["digest"],
                reads_during=len(during),
                read_errors=sum(not row[0] for row in during),
            )
            print(result["writes"])
            save()
        assert not any(r["errors"] for r in result["profiles"])


if __name__ == "__main__":
    asyncio.run(
        run(
            int(sys.argv[1]),
            Path(sys.argv[2]),
            "--with-writes" in sys.argv or "--sustain" in sys.argv,
        )
    )
