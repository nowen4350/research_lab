"""Paired records, manifested cargo and a production deadline with costly copies."""

import argparse
import csv
import hashlib
import json
import logging
from collections import Counter, defaultdict
from datetime import datetime
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from statistics import mean, median

from data.evidence import anchors, archived, normalized, read

HERE = Path(__file__).parent
RESULTS = HERE / "history-results.json"
INPUTS = HERE / "history-inputs.json"


def batches(seed, delay, arrivals, *, reinvest=False):
    """One working line spends its round on either one batch or one new line."""
    if delay < 1 or seed < 0 or any(k < 0 for k in arrivals):
        raise ValueError("Invalid time, initial stock or supply")
    horizon = len(arrivals)
    stop = horizon if reinvest else max(0, horizon - delay - 1)
    made = [0]
    output = []
    kits = 0
    for t, new in enumerate(arrivals):
        kits += new
        active = seed + made[max(0, t + 1 - delay)]
        launches = min(active, kits) if t < stop else 0
        kits -= launches
        output.append(active - launches)
        made.append(made[-1] + launches)
    return {
        "launches": made[-1],
        "lines_next_round": seed + made[max(0, horizon + 1 - delay)],
        "output": output,
        "batches": sum(output),
    }


def ceiling(seed, delay, arrivals):
    # ResearchLab.CopyOutput.limit. Cumulative launches count in several rounds.
    g = [0]
    supply = 0
    for j, k in enumerate(arrivals, 1):
        supply += k
        g.append(min(supply, g[-1] + seed + g[max(0, j - delay)]))
    return seed * len(arrivals) + sum(g[1 : max(1, len(arrivals) - delay)])


def uncertain(horizon, delay, survival):
    """Capacity with abundant kits and an independent chance the order stays open."""
    if not isinstance(survival, Fraction) or not 0 <= survival <= 1 or delay < 1 or horizon < 0:
        raise ValueError("Expected a probability, positive delay and finite horizon")
    value = [Fraction(0)]
    copy = []
    for left in range(1, horizon + 1):
        child = survival**delay * value[max(0, left - delay)]
        copy.append(child > 1)
        value.append(survival * value[-1] + max(1, child))
    return value[-1], list(reversed(copy))


def plans():
    stock = [63, 0, 0, 0, 0, 0]
    policies = {
        "plenty": stock,
        "six_early": [6, 0, 0, 0, 0, 0],
        "six_even": [1] * 6,
        "six_late": [0, 0, 0, 0, 0, 6],
        "none": [0] * 6,
    }
    out = {}
    for label, kits in policies.items():
        out[label] = {}
        for delay in range(1, 7):
            schedule = batches(1, delay, kits)
            if schedule["batches"] != ceiling(1, delay, kits):
                raise ValueError("Schedule did not attain ceiling")
            out[label][str(delay)] = schedule["batches"]
    out["produce"] = batches(1, 1, stock)
    out["reinvest"] = batches(1, 1, stock, reinvest=True)
    out["open_order"] = {}
    for p in (Fraction(1, 2), Fraction(4, 5), Fraction(1)):
        expected, decisions = uncertain(6, 1, p)
        out["open_order"][str(float(p))] = {
            "copy": decisions,
            "copy_rounds": sum(decisions),
            "expected": float(expected),
        }
    return out


def shipments(rows):
    """Group consignments by departure. Repeated IMO numbers can be new voyages."""
    trips = {}
    tonnes = Counter()
    first = Counter()
    for r in rows:
        key = int(r["Outbound Sequence"])
        day = datetime.strptime(r["Departure"], "%d/%m/%Y").date()
        ship = r["IMO"].strip()
        tons = int(r["Tonnage"].replace(",", ""))
        if r["Status"] not in ("Outbound", "Outbound +") or tons <= 0 or not ship or key < 1:
            raise ValueError("Bad cargo row")
        if trips.setdefault(key, (day, ship)) != (day, ship):
            raise ValueError("Conflicting voyage identifiers")
        first[key] += r["Status"] == "Outbound"
        tonnes[key] += tons
    if not trips or set(trips) != set(range(1, len(trips) + 1)) or set(first.values()) != {1}:
        raise ValueError("Expected one primary row per consecutive voyage")
    return [(day, ship, tonnes[k]) for k, (day, ship) in trips.items()]


def period(trips, start, end):
    """Mean cargo per ship within a period, retaining all sailings."""
    group = defaultdict(list)
    for day, ship, tons in trips:
        if start <= day.isoformat() < end:
            group[ship].append(tons)
    if not group:
        raise ValueError("Empty period")
    loads = {ship: Fraction(sum(a), len(a)) for ship, a in group.items()}
    voyages = sum(map(len, group.values()))
    total = sum(map(sum, group.values()))
    return {
        "departures": voyages,
        "vessels": len(group),
        "tonnes": total,
        "per_departure": round(total / voyages, 2),
    }, loads


def matched(a, b):
    common = sorted(a.keys() & b.keys())
    if len(common) < 2:
        raise ValueError("Need two matched ships for a deletion check")
    x, y = [[period[k] for k in common] for period in (a, b)]
    changes = [j - i for i, j in zip(x, y, strict=True)]
    delta = sum(changes)
    deleted = [(delta - v) / (len(changes) - 1) for v in changes]
    return {
        "ships": len(common),
        "first": round(float(mean(x)), 2),
        "last": round(float(mean(y)), 2),
        "mean_change": round(float(mean(changes)), 2),
        "median_change": round(float(median(changes)), 2),
        "up": sum(t > 0 for t in changes),
        "down": sum(t < 0 for t in changes),
        "delete_one_range": [round(float(s), 2) for s in (min(deleted), max(deleted))],
    }


def cargo(rows):
    trips = shipments(rows)
    periods = {
        "2022Q4": ("2022-10-01", "2023-01-01"),
        "2023Q1": ("2023-01-01", "2023-04-01"),
        "2023Q2": ("2023-04-01", "2023-07-01"),
        "second90": ("2023-04-01", "2023-06-30"),
    }
    series = {name: period(trips, *bounds) for name, bounds in periods.items()}
    base, a = series["2023Q1"]
    end, b = series["2023Q2"]
    expected = Fraction(base["tonnes"] * end["departures"], base["departures"])
    overlap = a.keys() & b.keys()
    common_loads = []
    for name in ("2023Q1", "2023Q2"):
        s, e = periods[name]
        loads = [tons for day, ship, tons in trips if ship in overlap and s <= day.isoformat() < e]
        if len(loads) != len(overlap):
            raise ValueError("Aggregate decomposition requires one crossing per common ship")
        common_loads.append(sum(loads))
    return {
        "common_tonnes": common_loads,
        "rows": len(rows),
        "voyages": len(trips),
        "tonnes": sum(v[2] for v in trips),
        "quarters": {k: s for k, (s, _) in series.items()},
        "same_ships": matched(a, b),
        "same_days": matched(a, series["second90"][1]),
        "earlier": matched(series["2022Q4"][1], a),
        "q2_at_q1_average": round(float(expected), 2),
        "load_offset": round(float(end["tonnes"] - expected), 2),
    }


def trials(lines):
    times = []
    count = 0
    for count, row in enumerate(csv.reader(lines), 1):
        i, success, exit_time = map(int, row)
        if i != count or min(success, exit_time) != 0 or max(success, exit_time) <= 0:
            raise ValueError("Expected one recorded outcome")
        if success:
            times.append(success)
    if count != 20 or len(times) != 9:
        raise ValueError("Mismatch with Table II and published total")
    return {
        "trials": count,
        "successes": len(times),
        "mean_success_seconds": round(mean(times), 2),
        "by_second": {str(t): sum(v <= t for v in times) for t in (180, 240, 300, 330)},
    }


def replay(root, ledger, find=None):
    data = root / ledger["version"]
    volumes = {}
    hits = 0
    for name, item in ledger["documents"].items():
        path = data / name
        if item["format"] in {"csv", "epub"}:
            if (
                path.stat().st_size != item["bytes"]
                or hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]
            ):
                raise ValueError(f"Changed input {name}")
            if item["format"] == "epub":
                records = import_module("research.capital-worlds.decision_records").records
                texts = dict(records(path))
                volumes[name] = len(texts)
                for c in item["checks"]:
                    if normalized(c["text"]) not in normalized(texts[c["document"]]):
                        raise ValueError(f"Changed passage {name} {c}")
                if find:
                    for number, body in texts.items():
                        if normalized(find) in normalized(body):
                            print(name, number, body[:95])
                            hits += 1
            else:
                with path.open(encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    if any(c["text"] not in reader.fieldnames for c in item["checks"]):
                        raise ValueError("Missing field")
                    grain = cargo(list(reader))
        else:
            archived(data, path.stem, item)
            if not item.get("inventory"):
                anchors(path, item)
    if find and not hits:
        raise ValueError("No matches in either US volume")
    table = trials((data / "lee.txt").read_text().splitlines()[3:])
    return {"volumes": volumes, "grain": grain, "assembly": table, "plans": plans()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--write", action="store_true")
    p.add_argument("--find", help="Search the two US volumes locally by phrase")
    args = p.parse_args()
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    ledger = read(INPUTS)
    if args.root:
        result = replay(args.root, ledger, args.find)
        if args.write:
            RESULTS.write_text(json.dumps(result, indent=2) + "\n")
        docs = ledger["documents"]
        print(
            len(docs),
            "digests,",
            sum(len(a["checks"]) for a in docs.values()),
            "passages and columns",
        )
    else:
        if args.write or args.find:
            p.error("Provide --root for source operations")
        result = read(RESULTS)
        result["plans"] = plans()
    if result != read(RESULTS):
        raise ValueError("Replay differs from the published result")
    print("Recomputed 30 schedules and two objectives.")
    if args.root:
        print(
            sum(result["volumes"].values()),
            "US records,",
            result["grain"]["voyages"],
            "voyages,",
            result["assembly"]["trials"],
            "assembly trials",
        )


if __name__ == "__main__":
    main()
