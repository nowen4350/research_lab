"""Commit decisions before scoring. No access to July 2026 imports or peak workbooks."""

import argparse
import calendar
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from fractions import Fraction
from pathlib import Path

import duckdb

from research.reallocation.trade_tape import CHINA, ZERO, read_month, sha

HERE = Path(__file__).resolve().parent
YEARS = (2023, 2024, 2026)
TAPES = ("2504", "2604", "2507", "2512")
RULES = ("mix", "trend", "exposure")


def digest(obj):
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def thresholds(days, slots):
    """Backward induction for selecting the maximum from a random permutation."""
    value = [Fraction(0)] * (slots + 1)
    start = [None] * (slots + 1)
    for i in range(days, 0, -1):
        for k in range(slots, 0, -1):
            # Descending k leaves both continuation values at i+1.
            gain = Fraction(i, days) + value[k - 1] - value[k]
            if gain >= 0:
                start[k] = i
                value[k] += gain / i
    return start, value[slots]


def schedules(values, slots=4):
    """Day numbers are weekdays in chronological order. None cannot trigger."""
    start, _ = thresholds(len(values), slots)
    actions = {"optimal_rank": [], "first": [], "wait_five": [], "daily": [], "none": []}
    high = 0
    for i, value in enumerate(values, 1):
        actions["daily"].append(i)
        if value is None or value <= high:
            continue
        high = value
        for rule in ("optimal_rank", "first", "wait_five"):
            left = slots - len(actions[rule])
            if not left:
                continue
            first = {"optimal_rank": start[left], "first": 1, "wait_five": 6}
            if i >= first[rule]:
                actions[rule].append(i)
    return actions


def grid_names():
    return [f"EIA930_BALANCE_{y}_{half}.csv" for y in YEARS for half in ("Jan_Jun", "Jul_Dec")]


def choose_days(root):
    paths = [str(root / f) for f in grid_names()]
    sql = """
    WITH readings AS (
      SELECT strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p') -
               INTERVAL 5 HOURS AS t, "Demand Forecast (MW)"::INT AS f
      FROM read_csv(?, header=true, all_varchar=true, union_by_name=true)
      WHERE "Balancing Authority" = 'ERCO'
    )
    SELECT t::DATE, count(*), count(distinct t), count(f), max(f)
    FROM readings WHERE month(t) BETWEEN 6 AND 9 AND hour(t) BETWEEN 14 AND 20
        AND isodow(t) <= 5
    GROUP BY 1 ORDER BY 1
    """
    values = {}
    with duckdb.connect(config={"threads": 3, "memory_limit": "1GiB"}) as db:
        for day, rows, hours, observed, high in db.execute(sql, [paths]).fetchall():
            if hours != rows:
                raise ValueError(f"Repeated hour on {day}")
            if observed == 7:
                values[day] = high
    choices = {}
    for y in YEARS:
        for m in range(6, 10):
            days = [date(y, m, d) for d in range(1, calendar.monthrange(y, m)[1] + 1)]
            days = [d for d in days if d.weekday() < 5]
            series = [values.get(d) for d in days]
            if not any(series):
                raise ValueError(f"Missing month {y}-{m}")
            actions = schedules(series)
            best = max(range(len(days)), key=lambda i: series[i] or 0)
            choices[f"{y}-{m:02}"] = {
                "missing": series.count(None),
                "best_day": days[best].isoformat(),
                "actions": {k: [days[i - 1].isoformat() for i in v] for k, v in actions.items()},
            }
    return choices


def load(root, when):
    # Monthly July vs YTD April or December. The reader also verifies four independent totals.
    t = read_month(root, "20" + when, monthly=when.endswith("07"))
    rows = {}
    for code, (desc, units) in t.legend.items():
        if units in (b"KG", b"NO"):
            origins = t.origin[code]
            total = sum(v[0] for v in origins.values())
            china = origins.get(CHINA, ZERO)[0]
            if not 0 <= china <= total:
                raise ValueError(f"Negative import quantity in {when}")
            rows[code.decode()] = (desc, units.decode(), total, china)
    return rows, t.checks


def read_tapes(root, periods):
    with ProcessPoolExecutor(max_workers=2) as pool:
        return dict(zip(periods, pool.map(load, [root] * len(periods), periods), strict=True))


def growth(new, old):
    return min(Fraction(new, old), 2) if old else 1


def signals(old, new, base, annual):
    _, _, x, c = old
    _, _, y, d = new
    _, _, b, s = base
    _, _, a, h = annual
    return {
        "mix": (s * growth(d, c) + (b - s) * growth(y - d, x - c)) / Fraction(b),
        "trend": Fraction(y, x),
        "exposure": -Fraction(h, a),
    }


def rank(tapes, periods=TAPES):
    sources = [tapes[k][0] for k in periods]
    records = {"NO": {}, "KG": {}}
    for key in set.intersection(*(set(t) for t in sources)):
        rows = [t[key] for t in sources]
        old, _, base, annual = rows
        if len({r[:2] for r in rows}) != 1 or min(old[2], annual[2]) <= 0:
            continue
        if base[2] < 1000 or 4 * annual[3] < annual[2]:
            continue
        records[base[1]][key] = signals(*rows)
    return {
        unit: {r: sorted(table, key=lambda k: (table[k][r], k)) for r in RULES}
        for unit, table in records.items()
    }


def summary(ranks):
    out = {}
    for unit, lists in ranks.items():
        n = len(lists["mix"])
        if n < 20 or any(set(v) != set(lists["mix"]) or len(v) != n for v in lists.values()):
            raise ValueError("Incomplete common cohort")
        out[unit] = {"n": n, "budget": n // 10, "rankings_sha256": digest(lists)}
    return out


def lock(root, days, ranks):
    inputs = grid_names() + [f"IMDB{k}.ZIP" for k in TAPES]
    return {
        "plan": sha(HERE / "plan.md"),
        "choices": sha(HERE / "choose.py"),
        "inputs": {f: sha(root / f) for f in inputs},
        "texas": {
            "schedules_sha256": digest(days),
            "missing": sum(v["missing"] for v in days.values()),
            "months": len(days),
            "pauses": {
                k: sum(len(v["actions"][k]) for v in days.values())
                for k in next(iter(days.values()))["actions"]
            },
        },
        "imports": summary(ranks),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    data = read_tapes(args.root, TAPES)
    print(json.dumps(lock(args.root, choose_days(args.root), rank(data)), indent=2, sort_keys=True))
