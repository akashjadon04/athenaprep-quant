"""Build the dashboard's timeline from finished runs. No fabricated progress."""

import json
from pathlib import Path


def load(file):
    return json.loads((Path("docs/load") / file).read_text())


def build(prefix=""):
    data = []
    for name, slots in [("open", "open"), ("queue", "batch")]:
        d = load(prefix + "concurrent-" + name + ".json")
        evidence = load(prefix + slots + "-slots.json")
        records = []
        for r in d["rows"]:
            assert r.get("transport_ok")
            started = (
                r["result"]["inference"]["queue_seconds"] + r["start"]
                if name == "open"
                else r["first_running"]
            )
            records.append(
                {
                    "item": r.get("batch"),
                    "admitted": r["start"],
                    "running": round(started, 3),
                    "finished": r["finished"],
                    "passed": r["valid"],
                }
            )
        if name == "queue":
            records.sort(key=lambda row: (row["running"], row["finished"]))
        data.append(
            {
                "label": "Free-form" if name == "open" else "Question batches",
                "model": d["model"],
                "n": len(records),
                "seconds": d["seconds"],
                "p95": d["p95"],
                "peak": evidence["peak_slots"],
                "calls": evidence["calls"],
                "verified": d["verified"],
                "records": records,
            }
        )
    return data


if __name__ == "__main__":
    Path("data/runtime.json").write_text(
        json.dumps(build() + build("repeat-"), indent=2) + "\n"
    )
