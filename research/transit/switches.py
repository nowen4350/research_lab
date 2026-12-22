"""Forecast direction-specific changes using only the new schedule and older observations."""

import argparse
import csv
import json
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as F
from io import TextIOWrapper
from zipfile import ZipFile

from dispatch import freeze, plan, read
from flights import DESTINATIONS, HERE, ORIGINS, ROOT, context, digest, encode, pinned, save

SOURCE = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2014_12.zip"
SHA = "8884ae0ca2377b889b38fd065e6d70edfeda447af53085d4bc6a6bb25e4c72a8"
NAMES = ("raise_good", "raise_bad", "withdraw_good", "withdraw_bad", "unavailable")
WEIGHTS = (3, -1, 1, -3, 0)


def convert(root, download=False, *, year=2014, sha=SHA):
    folder = root / "transfer"
    folder.mkdir(exist_ok=True, parents=True)
    url = SOURCE.replace("2014_12", f"{year}_12")
    path = pinned(folder / "official.zip", url, sha, download=download, limit=40_000_000)
    records = {}
    with ZipFile(path) as z:
        (name,) = [f for f in z.namelist() if f.lower().endswith(".csv")]
        with z.open(name) as f, TextIOWrapper(f, encoding="utf-8-sig", newline="") as text:
            for r in csv.DictReader(text):
                a, b = r["Origin"], r["Dest"]
                if a not in ORIGINS or b not in DESTINATIONS:
                    continue
                if int(r["Year"]) != year or int(r["Month"]) != 12:
                    raise ValueError("Wrong month")
                number = int(r["Flight_Number_Reporting_Airline"])
                clock = int(r["CRSDepTime"])
                day = int(r["DayofMonth"])
                k = f"12{day:02}/{a}/{b}/{r['Reporting_Airline']}/{number}/{clock:04}"
                if k in records:
                    raise ValueError("Duplicate service key")
                group = context(a, clock, int(float(r["Distance"])))
                dep, arr = r["DepDelay"].strip(), r["ArrDelay"].strip()
                records[k] = (
                    group,
                    bisect_right([0, 5, 15, 30], float(dep)) if dep else None,
                    float(arr) >= 15 if arr else None,
                )
    if {k.split("/")[2] for k in records} != set(DESTINATIONS) or len(
        {k[:4] for k in records}
    ) != 31:
        raise ValueError("Incomplete targets")
    hashes = {}
    for col, key in enumerate(("schedule", "departures", "arrivals")):
        raw = encode((k, records[k][col]) for k in sorted(records))
        hashes[key] = digest(raw)
        target = folder / (key + ".jsonl")
        save(target, raw)
    return hashes


def category(model, signal, late):
    if signal is None or late is None:
        return 4
    if model["response"][signal] == model["default"]:
        return 5
    if model["default"]:
        return 2 + int(late)
    return int(not late)


def events(local, pooled, model):
    scale = 2 * sum(pooled) + 11
    weights = [scale * n + 100 * (2 * t + 1) for n, t in zip(local, pooled, strict=True)]
    totals = [0] * 6
    for i, w in enumerate(weights):
        index = 4 if i == 10 else category(model, i // 2, bool(i % 2))
        totals[index] += w
    probs = [F(x, sum(weights)) for x in totals[:5]]
    if value(probs) != model["gain"]:
        raise ValueError("Directional decomposition fails")
    return probs


def value(probs):
    return sum(w * p for p, w in zip(probs, WEIGHTS, strict=True))


def forecast(root, schedule):
    history, old = freeze(root, check=True)
    dep, dh = read(root, "departures")
    arr, ah = read(root, "arrivals")
    if old["observations_sha256"] != {"departures": dh, "arrivals": ah}:
        raise ValueError("Wrong calibration data")
    counts, _ = read(root, "counts")
    decisions = plan(counts, schedule)
    pooled = list(map(sum, zip(*counts.values(), strict=True)))
    base = {c: events(counts.get(c, [0] * 11), pooled, r) for c, r in decisions["rules"].items()}
    data = defaultdict(lambda: [0] * 6)
    for k, row in history["reservations"].items():
        c = row["context"]
        data[c, k.split("/")[2]][category(history["rules"][c], dep[k], arr[k])] += 1
    days = defaultdict(list)
    rows = decisions["reservations"]
    for k, v in rows.items():
        c = v["context"]
        cells = data[c, k.split("/")[2]]
        v["direction"] = [
            (100 * p + n) / (100 + sum(cells)) for p, n in zip(base[c], cells[:5], strict=True)
        ]
        v["original"] = base[c]
        days[k[:4]].append(k)
    for keys in days.values():
        order = sorted(
            keys, key=lambda k: (-value(rows[k]["direction"]), digest(f"transit/1/{k}".encode()))
        )
        for j, k in enumerate(order):
            rows[k]["calibrated"] = j < len(keys) // 4
    return decisions


def prepare(root, download=False, *, year=2014, sha=SHA):
    folder = root if year == 2014 else root / "years" / str(year)
    protocol = "switch-protocol.md" if year == 2014 else "years-protocol.md"
    partitions = convert(folder, download, year=year, sha=sha)
    schedule, source = read(folder / "transfer", "schedule")
    if partitions["schedule"] != source:
        raise ValueError("Schedule changed")
    choices = forecast(root, schedule)
    rows = choices["reservations"]
    lock = dict(
        archive=sha,
        protocol=digest((HERE / protocol).read_bytes()),
        partitions=partitions,
        training=digest((HERE / "commitment.json").read_bytes()),
        scheduled=len(rows),
        slots=sum(r["calibrated"] for r in rows.values()),
        predictions=digest(json.dumps(choices, sort_keys=True, default=str).encode()),
    )
    return choices, lock


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    print(json.dumps(prepare(ROOT, parser.parse_args().download)[1], indent=2))
