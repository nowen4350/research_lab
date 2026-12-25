"""Generate the prediction receipt with 2023 and 2024 only. Emit no product rows."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from offset_rules import panel, seasonal
from trade_tape import read_month, sha

HERE = Path(__file__).parent
FILES = ("protocol.md", "offset_lock.py", "offset_rules.py", "trade_tape.py")
BASE = ("202304", "202307", "202404", "202407")


def routines():
    return {k: sha(HERE / k) for k in FILES}


def digest(fixed):
    h = hashlib.sha256()
    for k in sorted(fixed):
        row = json.dumps(fixed[k].fingerprint(), sort_keys=True, separators=(",", ":"))
        h.update((row + "\n").encode())
    return h.hexdigest()


def receipt(a, b, inputs):
    records = {}
    for key, metric in (("general", 0), ("consumption", 1)):
        fixed, counts = panel(a, b, metric)
        if not fixed:
            raise ValueError("No predictions")
        records[key] = {
            "lines": len(fixed),
            "coverage": counts,
            "digest": digest(fixed),
            "high_with_no_alternative": dict(
                Counter(
                    x.unit.decode() for x in fixed.values() if x.group == "high" and not x.origins
                )
            ),
        }
    return {"version": 1, "routines": routines(), "inputs": inputs, "predictions": records}


def inputs(root):
    return {p: sha(root / f"IMDB{p[2:]}.ZIP") for p in BASE}


def reference(root, y):
    return seasonal(read_month(root, f"{y}04"), read_month(root, f"{y}07"))


def locked():
    lock = json.loads((HERE / "forecasts.json").read_bytes())
    if lock["routines"] != routines() or set(lock["inputs"]) != set(BASE):
        raise ValueError("Frozen plan or reader changed")
    return lock


def verify(a, b, files):
    if receipt(a, b, files) != locked():
        raise ValueError("Prediction receipt changed")


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    draft = receipt(reference(directory, 2023), reference(directory, 2024), inputs(directory))
    print(json.dumps(draft, indent=2, sort_keys=True))
