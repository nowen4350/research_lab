# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["pyreadr==0.5.4"]
# ///
"""Convert a pinned table into counts, a schedule and two separately sealed observations."""

import argparse
import json
import math
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from archive_pin import digest, pinned, save
finally:
    sys.path.pop(0)

SOURCE = (
    "https://raw.githubusercontent.com/tidyverse/nycflights13/"
    "2d67fceeb80b415ee8ba6d4b50bb0cb49c961a92/data/flights.rda"
)
DIGEST = "30252b3d787e832c1f7c9cb5adf270ea595f54e5dcb1d96778463a58ff79e714"
ROOT = Path(".local/transit")
DESTINATIONS = ("ATL", "ORD", "BOS", "PBI", "DFW", "DEN", "BNA", "PHX")
ORIGINS = ("EWR", "JFK", "LGA")
TRAIN = 211_430
TEST = 6_856
SLOTS = 1_703
FIELDS = "year month day origin dest carrier flight sched_dep_time distance dep_delay arr_delay"


def context(origin, clock, distance):
    hour, minute = divmod(clock, 100)
    if origin not in ORIGINS or not 0 <= hour < 24 or not 0 <= minute < 60:
        raise ValueError("Unexpected scheduled time or origin")
    if not 0 < distance < 10000:
        raise ValueError("Unexpected route length")
    return f"{origin}/{bisect_right([10, 14, 18], hour)}/{bisect_right([600, 1500], distance)}"


def split(rows, targets=DESTINATIONS):
    """Aggregate training labels and separate evaluation fields by scheduled ID."""
    keys, training_routes = set(), set()
    december = Counter()
    counts = defaultdict(lambda: [0] * 11)
    test = {}
    for year, month, day, origin, dest, carrier, number, clock, miles, dep, arr in rows:
        if date(year, month, day).year != 2013:
            raise ValueError("Expected a 2013 schedule")
        key = f"{month:02}{day:02}/{origin}/{dest}/{carrier}/{number:d}/{clock:04}"
        if key in keys:
            raise ValueError("Duplicate service key")
        keys.add(key)
        group = context(origin, clock, miles)
        if month == 12:
            december[dest] += 1
        fit = month <= 10 and dest not in targets
        evaluate = month == 12 and dest in targets
        if not (fit or evaluate):
            continue
        signal = None if math.isnan(dep) else bisect_right([0, 5, 15, 30], dep)
        label = None if math.isnan(arr) else arr >= 15
        if fit:
            training_routes.add((origin, dest))
            cell = 10 if signal is None or label is None else 2 * signal + label
            counts[group][cell] += 1
        else:
            test[key] = group, signal, label
    return counts, test, training_routes, december, len(keys)


def validate(counts, test, routes, december, total):
    selected = tuple(sorted(december, key=lambda dest: (december[dest], dest), reverse=True)[:24:3])
    days = Counter(k[:4] for k in test)
    if (
        selected != DESTINATIONS
        or total != 336_776
        or sum(map(sum, counts.values())) != TRAIN
        or len(routes) != 198
        or len({dest for _, dest in routes}) != 96
        or any(dest in DESTINATIONS for _, dest in routes)
        or len(test) != TEST
        or len({k[5:12] for k in test}) != 23
        or len(days) != 31
        or sum(n // 4 for n in days.values()) != SLOTS
    ):
        raise ValueError("Schedule, destinations or training coverage differ from the protocol")


def encode(rows):
    return "".join(json.dumps(row, allow_nan=False) + "\n" for row in rows).encode()


def prepare(root, download):
    import pyreadr

    path = pinned(root / "flights.rda", SOURCE, DIGEST, download=download)
    flights = pyreadr.read_r(str(path))["flights"][FIELDS.split()]
    data = split(flights.itertuples(index=False, name=None))
    validate(*data)
    counts, test = data[:2]
    save(root / "counts.jsonl", encode(sorted(counts.items())))
    hashes = {}
    for i, name in enumerate(["schedule", "departures", "arrivals"]):
        raw = encode((k, test[k][i]) for k in sorted(test))
        save(root / f"{name}.jsonl", raw)
        if name != "schedule":
            hashes[name] = digest(raw)
    save(root / "seals.jsonl", encode([hashes]))
    print(f"Validated {TRAIN:,} training flights and {len(test):,} scheduled tests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    prepare(args.root, args.download)
