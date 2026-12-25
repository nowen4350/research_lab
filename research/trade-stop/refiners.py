"""Compare refinery output, reported use and gross exports. Country-quarter results."""

import calendar
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

import refinery_audit
from allocation_rules import KEYS, MONTHS, SKIP, classify, protected, sample

HERE = Path(__file__).parent
FILE = "iran-jodi-secondary.zip"
NAME = ("output", "use", "exports")
OPTIONAL = ("TOTIMPSB", "RECEIPTS", "PTRANSF", "IPTRANSF", "STATDIFF")
HEADER = (
    b"REF_AREA,TIME_PERIOD,ENERGY_PRODUCT,FLOW_BREAKDOWN,UNIT_MEASURE,OBS_VALUE,ASSESSMENT_CODE"
)


def number(s):
    if s in (b"x", b"-", b""):
        return None
    if not re.fullmatch(rb"-?\d+(?:\.\d+)?", s):
        raise ValueError(s)
    return F(s.decode())


def observations(path, detail=None):
    rows = defaultdict(dict)
    with zipfile.ZipFile(path) as bag:
        (item,) = bag.namelist()
        with bag.open(item) as raw, io.BufferedReader(raw, 2**20) as data:
            if data.readline().strip() != HEADER:
                raise ValueError("JODI header")
            for row in data:
                if detail is not None and row.startswith((b"KR,202", b"LT,202")):
                    refinery_audit.detail(row, detail, number)
                if b",TOTPRODS," not in row:
                    continue
                place, period, product, field, unit, val, code = row.strip().split(b",")
                if product != b"TOTPRODS" or period < b"2016-03" or period > b"2026-09":
                    continue
                flow = field.decode()
                if (flow not in KEYS + OPTIONAL or unit != b"KBD") and (
                    flow != "CLOSTLV" or unit != b"KBBL"
                ):
                    continue
                if code not in (b"1", b"2", b"3") or not re.fullmatch(b"[A-Z]{2}", place):
                    raise ValueError((place, flow, code))
                key = (period.decode(), flow)
                rec = rows[place.decode()]
                rec[key] = (number(val), code.decode()) if key not in rec else (None, "duplicate")
    if not rows:
        raise ValueError("No JODI reports")
    return rows


def quarter(book, year, months, blue=False):
    days = sum(calendar.monthrange(year, m)[1] for m in months)
    totals = {}

    def value(m, k):
        n, flag = book.get((f"{year}-{m:02d}", k), (None, None))
        return None if blue and flag != "1" else n

    for key in KEYS + OPTIONAL:
        vals = [value(m, key) for m in months]
        if key in KEYS and any(v is None or v < 0 for v in vals):
            return None
        totals[key] = (
            None
            if None in vals
            else sum(calendar.monthrange(year, m)[1] * v for m, v in zip(months, vals, strict=True))
            / days
        )
    for term, m in (("initial", months[0] - 1), ("closing", months[-1])):
        totals[term] = value(m, "CLOSTLV")
    if totals["initial"] is not None and totals["closing"] is not None:
        totals["draw"] = (totals["initial"] - totals["closing"]) / days
    else:
        totals["draw"] = None
    return totals


def paired(data, year, blue=False):
    def match(book, months):
        values = [quarter(book, y, months, blue) for y in (year - 1, year)]
        return values if all(values) else None

    return {k: [match(book, months) for months in MONTHS] for k, book in data.items()}


def pct(a, b):
    return round(float(100 * a / b), 4) if b else None


def rates(group):
    def average(key, j):
        return sum(p[j][key] for p in group)

    return {name: pct(average(k, 1), average(k, 0)) for name, k in zip(NAME, KEYS, strict=True)}


def bridge(group):
    def complete(pair):
        return all(r[k] is not None for r in pair for k in ("TOTIMPSB", "draw"))

    usable = [p for p in group if complete(p)]

    def delta(k):
        return sum(new[k] - old[k] for old, new in usable)

    changes = {
        "output": delta("REFGROUT"),
        "imports": delta("TOTIMPSB"),
        "export_release": -delta("TOTEXPSB"),
        "draw": delta("draw"),
    }
    changes["unassigned"] = delta("TOTDEMO") - sum(changes.values())
    changes["use"] = delta("TOTDEMO")
    if usable and all(r["STATDIFF"] is not None for p in usable for r in p):
        changes["statistical_contribution"] = -delta("STATDIFF")
        changes["other_in_unassigned"] = changes["unassigned"] + delta("STATDIFF")
    return {
        "areas": len(usable),
        "delta_kbd": {k: round(float(v), 3) for k, v in changes.items()} if usable else None,
    }


def vote(pairs, cohort, t):
    names = [k for k in cohort if pairs[k][t] and min(pairs[k][t][0][j] for j in KEYS) >= 25]
    panel = [pairs[k][t] for k in names]
    return {
        "comparable": len(panel),
        "higher_use_retention": sum(map(protected, panel)),
        "pooled_pct": rates(panel) if panel else None,
        "balance": bridge(panel),
    }


def variants(pairs):
    out = {}
    for threshold in [0, 5, 10, 15]:
        cohort = []
        for k, series in pairs.items():
            if k in SKIP or not series[0]:
                continue
            old, new = series[0]
            lost = old["REFGROUT"] - new["REFGROUT"]
            if (
                min(old[j] for j in KEYS) >= 25
                and lost >= 25
                and 100 * lost >= threshold * old["REFGROUT"]
            ):
                cohort.append(k)
        if threshold == 5 and sorted(cohort) != sample(pairs):
            raise ArithmeticError("Primary cohort")
        out[str(threshold)] = [vote(pairs, cohort, t) for t in (0, 1)]
    return out


def assessment(data, areas, pairs):
    counts = Counter()
    for k in areas:
        for t, months in enumerate(MONTHS):
            p = pairs[k][t]
            if p is None or min(p[0][key] for key in KEYS) < 25:
                continue
            for year in (2025, 2026):
                for m in months:
                    for key in KEYS:
                        counts[data[k][f"{year}-{m:02d}", key][1]] += 1
    return dict(counts)


def summarize(data):
    pairs = paired(data, 2026)
    cohort = sample(pairs)
    reached = [p[0] for k, p in pairs.items() if k not in SKIP and p[0]]
    panel = {
        k: [
            None
            if not p or min(p[0][j] for j in KEYS) < 25
            else {"retention_pct": rates([p]), "use_greater": protected(p), "balance": bridge([p])}
            for p in pairs[k]
        ]
        for k in cohort
    }
    history = {}
    for year in range(2017, 2026):
        prior = paired(data, year)
        history[str(year)] = [vote(prior, sample(prior), t) for t in (0, 1)]
    stable = paired(data, 2026, blue=True)

    def noisy(key):
        old, new = pairs[key][0]
        if None in (old["STATDIFF"], new["STATDIFF"]):
            return True
        return abs(old["STATDIFF"] - new["STATDIFF"]) >= old["REFGROUT"] - new["REFGROUT"]

    flagged = [k for k in cohort if noisy(k)]
    return {
        "areas": len(data),
        "outside_screen": len(set(data) - SKIP),
        "comparable_q2": len(reached),
        "minimum_q2": sum(min(p[0][k] for k in KEYS) >= 25 for p in reached),
        "assessment_cells": assessment(data, cohort, pairs),
        "decisions": classify(pairs),
        "panel": panel,
        "missing_or_large_statistical_swing": flagged,
        "without_flagged": [
            vote(pairs, [k for k in cohort if k not in flagged], t) for t in (0, 1)
        ],
        "sensitivity": variants(pairs),
        "code_one_only": [vote(stable, sample(stable), t) for t in (0, 1)],
        "history": history,
    }


def run(root):
    index = json.loads((HERE / "iran-inputs.json").read_bytes())
    (record,) = [x for x in index["files"] if x["file"] == FILE]
    path = root / FILE
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != record["sha256"]:
            raise ValueError("Different JODI input")
    details = {}
    results = summarize(observations(path, details))
    results["lithuania"] = refinery_audit.lithuania(root, details, number)
    results["korea"] = refinery_audit.korea(details)
    return results
