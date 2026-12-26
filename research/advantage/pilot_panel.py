"""Recreate the two historical approval panels. No license or application leaves the job."""

import csv
import io
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from fractions import Fraction as Q
from pathlib import Path
from zipfile import ZipFile

import pilot_screen as rule


def places(frame):
    return {
        city: rule.month(date.fromisoformat(start))
        for k, start in rule.PILOTS.items()
        for city in [k, *frame.peers(k)]
    }


def revision(path, errors):
    """The 2025 vintage splits each utility and codes photovoltaic inverters separately."""
    with ZipFile(path) as z:
        for utility in ("PGE", "SCE"):
            parts = [
                file
                for file in z.namelist()
                if file.startswith(utility + "_") and file.lower().endswith(".csv")
            ]
            if len(parts) != 2:
                raise ValueError("Expected historical and recent data")
            seen = set()
            for part in parts:
                with (
                    z.open(part) as bio,
                    io.TextIOWrapper(bio, encoding="latin-1", newline="") as f,
                ):
                    reader = csv.reader(f, strict=True)
                    header = next(reader)
                    names = header[:32]
                    if len(set(names)) != 32:
                        raise ValueError("Revised header")
                    for row in reader:
                        if len(row) == 1 and row[0].startswith("Generated "):
                            errors["footer"] += 1
                            continue
                        if len(row) != len(header):
                            raise ValueError((part, reader.line_num, len(row), len(header)))
                        errors["rows"] += 1
                        r = dict(zip(names, row[:32], strict=True))
                        value = r["Technology Type"].strip().upper()
                        if value in ("PHOTOVOLTAIC", "PHOTOVOLTAIC, EXTERNAL INVERTER"):
                            r["Technology Type"] = "Solar PV"
                        item = rule.classify(r, utility)
                        if isinstance(item, str):
                            errors[item] += 1
                            continue
                        if item.key in seen:
                            raise ValueError("Duplicate across revision files")
                        seen.add(item.key)
                        errors["eligible"] += 1
                        yield item


@dataclass
class Sample:
    counts: Counter
    rows: dict[tuple[str, str], rule.Approval]


def select(sample, dates):
    selected = {}
    for row in sample:
        if row.city not in dates:
            continue
        if -24 <= row.period - dates[row.city] <= 15:
            selected[row.city[0], row.key] = row
    return selected


def read(path: Path, dates, *, revised=False):
    counts = Counter()
    rows = select((revision if revised else rule.records)(path, counts), dates)
    if not rows or sum(counts.values()) - counts["footer"] != 2 * counts["rows"]:
        raise ValueError("Empty or unbalanced sample")
    return Sample(counts, rows)


def panel(rows, dates, applications=False):
    result = defaultdict(Counter)
    for row in rows.values():
        age = row.period - dates[row.city]
        for i, start in [(-2, -24), (-1, -12), (1, 1), (2, 4)]:
            if start <= age < start + 12:
                result[row.city, i][row.firm] += 1 if applications else row.watts
    for k in dates:
        for period in (-2, -1, 1, 2):
            if result[k, period].total() <= 0:
                raise ValueError("missing required city window")
    return dict(result)


def exposure(row, leaders):
    return sum(row[k] for k in leaders)


def fraction(row, leaders):
    return Q(exposure(row, leaders), row.total())


def percent(q):
    return round(100 * float(q), 5)


def groups(frame, k):
    return {"L": set(frame.leaders(k)), "X": set(rule.top(frame.outside(k), 10))}


def portfolio(v, group):
    return {
        "total": v.total(),
        "unknown": v[rule.UNKNOWN],
        **{code: exposure(v, ids) for code, ids in group.items()},
        "both": exposure(v, group["X"] & group["L"]),
    }


def comparison(data, frame, k, group, pre=-1, post=1):
    def change(city):
        leaders = groups(frame, city)[group]
        return fraction(data[city, post], leaders) - fraction(data[city, pre], leaders)

    a, b, c = map(change, [k, *frame.peers(k)])
    return {"own": a, "vs_first": a - b, "vs_second": a - c, "relative": rule.delta([a, b, c])}


def scenario(data, frame, k, group, weights):
    main = comparison(data, frame, k, group)
    prior = comparison(data, frame, k, group, -2, -1)["relative"]
    lag = comparison(data, frame, k, group, -1, 2)["relative"]
    counts = comparison(weights, frame, k, group)["relative"]
    return {
        key: percent(v)
        for key, v in {
            **main,
            "placebo": prior,
            "detrended": main["relative"] - prior,
            "lag": lag,
            "count": counts,
        }.items()
    }


def summary(frame, sample):
    dates = places(frame)
    data = panel(sample.rows, dates)
    weights = panel(sample.rows, dates, True)
    effects, verdict = rule.score(frame, data)
    detail = {}
    for city in dates:
        groups_here = groups(frame, city)
        before = frame.volume[city]
        actual = data[city, 1]
        errs = rule.loss(rule.predict(frame, city), actual)
        detail[city[2]] = {
            "watts": [portfolio(data[city, t], groups_here) for t in (-2, -1, 1, 2)],
            "applications": [portfolio(weights[city, t], groups_here) for t in (-2, -1, 1, 2)],
            "shared_licenses": len(groups_here["X"] & groups_here["L"]),
            "absent_in_training": sum(
                w for s, w in actual.items() if s != rule.UNKNOWN and s not in before
            ),
            "tv": [percent(q) for q in errs],
        }
    return {
        "rows": dict(sample.counts),
        "in_windows": len(sample.rows),
        "markets": detail,
        "effects": {
            k[2]: {g: scenario(data, frame, k, g, weights) for g in ("L", "X")} for k in rule.PILOTS
        },
        "decisions": verdict,
        "points": {k: {c: percent(v) for c, v in value.items()} for k, value in effects.items()},
        "mean": {c: percent(sum(r[c] for r in effects.values()) / len(effects)) for c in verdict},
    }


def changes(a, b):
    both = a.rows.keys() & b.rows.keys()
    return {
        "only_2022": len(a.rows) - len(both),
        "only_2025": len(b.rows) - len(both),
        "common": len(both),
        **{
            f: sum(getattr(a.rows[k], f) != getattr(b.rows[k], f) for k in both)
            for f in ["city", "period", "watts", "firm"]
        },
    }
