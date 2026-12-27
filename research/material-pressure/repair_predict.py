"""Second locked forecast receipt. Same decision model, different source interpretation."""

import argparse
import json
from pathlib import Path

from repair import rebuild_panel, repaired
from risk_data import build
from risk_predict import TARGET, forecast, seal
from risk_rules import HERE, digest, sha

from data.evidence import read

CORRECTION = HERE / "repair-predictions.json"


def fitted(root):
    panel = build(root)
    first = forecast(panel)
    if seal(panel, first[0], first[2]) != read(TARGET):
        raise ValueError("Original forecast changed")
    with repaired(root) as (temp, check):
        after = rebuild_panel(panel, temp, root)
    second = forecast(after)
    if first[0].keys() != second[0].keys():
        raise ValueError("Changed coverage")
    different = 0
    for k, p in first[0].items():
        if p != second[0][k]:
            if k[2] in ("history", "context"):
                raise ValueError("Changed baseline")
            different += 1
    record = {
        "parent": read(TARGET)["lock_digest"],
        "correction": {
            n: sha(HERE / n) for n in ("repair.py", "repair-plan.md", "repair_predict.py")
        },
        "record_check": check,
        "prediction_changes": different,
        "new": seal(after, second[0], second[2]),
    }
    return {"original": (panel, *first), "corrected": (after, *second)}, {
        **record,
        "correction_lock": digest(record),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    _, locked = fitted(args.root)
    if args.write:
        args.write.write_text(json.dumps(locked, indent=2) + "\n")
    elif read(CORRECTION) != locked:
        raise ValueError("New forecast changed")
    print(locked["prediction_changes"], "prediction changes", locked["correction_lock"])
