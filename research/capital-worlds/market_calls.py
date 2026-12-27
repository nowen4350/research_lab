"""Freeze the destination rule and the aggregate comparisons before evaluation."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = [
    "2025 shared third-market SI2 dollars > 10 times US sales to CN",
    "2025 normalized SI2 overlap > 0.5",
    "normalized SI2 overlap in 2025 > 2015",
    "directly supported portion of 2025 SI2 overlap < 0.5",
    "top ten by 2020 overlap capture more simultaneous movement than top ten by US sales",
]


def choose(base, budget=10):
    return {
        "overlap": sorted(base, key=lambda k: (-min(base[k][0], base[k][1]), k))[:budget],
        "sales": sorted(base, key=lambda k: (-base[k][0], k))[:budget],
    }


def movement(first, last):
    u, c, total = first
    x, y, scale = last
    return max(0, min(u - x * total / scale, y * total / scale - c))


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def freeze():
    record = {
        "files": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("markets-plan.md", "market_calls.py")
        },
        "predictions": RULES,
    }
    return {**record, "prediction_sha256": digest(record)}


if __name__ == "__main__":
    print(json.dumps(freeze(), indent=2))
