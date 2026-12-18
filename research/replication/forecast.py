"""Freeze marginal forecasts. This step only reads the pilot and packet partitions."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from packets import BUDGET, COST, POLICIES, predict
from sites import DIGEST, ROOT, check, digest, save

HERE = Path(__file__).resolve().parent


def read(root, name):
    data = (root / f"{name}.jsonl").read_bytes()
    rows = [json.loads(line) for line in data.splitlines()]
    check(rows, name)
    return rows, digest(data)


def prepare(rows):
    tasks, slates = defaultdict(list), {}
    for task, slate, _, hit in rows:
        tasks[task].append(hit)
        slates[task] = slate
    return tasks, slates


def freeze(root, *, verify=False):
    pilot, pilot_hash = read(root, "pilot")
    packet, packet_hash = read(root, "packet")
    starting, slates = prepare(pilot)
    extra, check_slates = prepare(packet)
    if slates != check_slates:
        raise ValueError("Mismatched pilot and packet tasks")
    forecasts = predict(starting, extra)
    raw = (json.dumps(forecasts, default=str, sort_keys=True) + "\n").encode()
    manifest = {
        "source_sha256": DIGEST,
        "pilot_sha256": pilot_hash,
        "packet_sha256": packet_hash,
        "predictions_sha256": digest(raw),
        "tasks": len(forecasts),
        "policies": list(POLICIES),
        "budget": BUDGET,
        "packet_cost": str(COST),
    }
    path = root / "predictions.json"
    if verify:
        if manifest != json.loads((HERE / "commitment.json").read_bytes()):
            raise ValueError("Predictions or inputs differ from the public commitment")
        if raw != path.read_bytes():
            raise ValueError("Private forecasts do not reproduce")
    else:
        save(path, raw)
    return forecasts, slates, manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true", help="Verify the public commitment")
    args = parser.parse_args()
    _, _, summary = freeze(args.root, verify=args.check)
    print(json.dumps(summary, indent=2))
