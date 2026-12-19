"""Extract slot events only, from logs of an isolated, dedicated Ollama runtime."""

import json
import re
import sys
from pathlib import Path


def timeline(lines):
    active = set()
    peak = 0
    events = []
    for line in lines:
        hit = re.search(
            r"slot +(?:init_sampler|release): id +([0-9]+) [|] task ([0-9]+) [|] (init sampler|stop processing)",
            line,
        )
        if hit:
            slot, task, verb = hit.groups()
            if verb == "init sampler":
                assert slot not in active
                active.add(slot)
            else:
                active.remove(slot)
            events.append({"slot": int(slot), "task": int(task), "event": verb})
            peak = max(peak, len(active))
    assert not active
    return {"peak_slots": peak, "calls": len(events) // 2, "events": events}


if __name__ == "__main__":
    log, start, end, dest = sys.argv[1:]
    lines = Path(log).read_text().splitlines()[int(start) : int(end)]
    report = timeline(lines)
    Path(dest).write_text(json.dumps(report, indent=2) + "\n")
    print(report["calls"], report["peak_slots"])
