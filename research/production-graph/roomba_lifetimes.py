"""Reconcile Roomba parts lists and bound what the service records say about lifetimes."""

import argparse
import hashlib
import json
import math
import random
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

from magnet_hours import check_sources, flat
from pypdf import PdfReader

HERE = Path(__file__).parent
RECORD = HERE / "roomba-lifetimes.json"
OUTCOMES = ("Fixed", "Repairable", "End of life")


def reconcile(ledger):
    """Itemized grams against the declared weight, and each group's share of the itemized sum."""
    groups = defaultdict(float)
    for _, _, grams, group, _ in ledger["rows"]:
        if grams <= 0:
            raise ValueError("Every part needs a positive mass")
        groups[group] += grams
    total = sum(groups.values())
    if not total:
        raise ValueError("Empty ledger")
    residual = ledger["declared_g"] - total
    return {
        "dated": ledger["dated"],
        "rows": len(ledger["rows"]),
        "declared_g": ledger["declared_g"],
        "itemized_g": round(total, 2),
        "residual_g": round(residual, 2),
        "residual_pct": round(100 * residual / ledger["declared_g"], 2),
        "grams": {k: round(v, 2) for k, v in sorted(groups.items())},
        "pct": {k: round(100 * v / total, 1) for k, v in sorted(groups.items())},
    }


def cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def exact(k, n, tail=0.025):
    """Clopper-Pearson limits for k events in n robots."""
    if not 0 <= k <= n or n < 1:
        raise ValueError("Need 0 <= k <= n")

    def solve(above):
        low, high = 0.0, 1.0
        for _ in range(60):
            mid = (low + high) / 2
            low, high = (low, mid) if above(mid) else (mid, high)
        return low

    lower = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, n, p) > tail)
    upper = 1.0 if k == n else solve(lambda p: cdf(k, n, p) < tail)
    return lower, upper


def cohort_bounds(cohort):
    """Event share at six months. The interval spans sampling error and the disputed count."""
    (low, high), n = cohort["events"], cohort["robots"]
    out = {"robots": n, "event": cohort["event"], "share_pct": [100 * low / n, 100 * high / n]}
    if cohort["complete"]:
        out["interval_pct"] = [100 * exact(low, n)[0], 100 * exact(high, n)[1]]
    else:
        out["lower_limit_pct"] = round(100 * exact(low, n, 0.05)[0], 2)
    return {k: [round(x, 2) for x in v] if isinstance(v, list) else v for k, v in out.items()}


def survival(rows):
    """Kaplan-Meier steps for (entry age, exit age, retired). Handles late entry and censoring."""
    if not rows or any(not 0 <= entry < leave for entry, leave, _ in rows):
        raise ValueError("Every robot needs 0 <= entry < exit")
    entries = sorted(entry for entry, _, _ in rows)
    exits = sorted(leave for _, leave, _ in rows)
    retired = Counter(leave for _, leave, event in rows if event)
    s, steps = 1.0, []
    for t in sorted(retired):
        at_risk = bisect_left(entries, t) - bisect_left(exits, t)
        s *= 1 - retired[t] / at_risk
        steps.append((t, s))
    return steps


def median_life(rows):
    return next((t for t, s in survival(rows) if s <= 0.5), None)


def illustrate(robots, years, runs=300, median=5.0, shape=2.0, seed=0):
    """INVENTED data. How often would a cohort bought new and followed for `years` show a median?"""
    rng, scale, found = random.Random(seed), median / math.log(2) ** (1 / shape), []
    for _ in range(runs):
        lives = [rng.weibullvariate(scale, shape) for _ in range(robots)]
        value = median_life([(0, min(x, years), x <= years) for x in lives])
        if value is not None:
            found.append(value)
    found.sort()
    n = len(found)
    middle = [round(found[int(q * n)], 1) for q in (0.05, 0.95)] if n >= runs / 2 else None
    return {"median_seen_pct": round(100 * n / runs), "middle_90pct_years": middle}


def seen_median(growth, median=5.0, shape=2.0, step=0.005):
    """INVENTED fleet. Median age among failures seen now, with sales growing by `growth`."""
    scale = median / math.log(2) ** (1 / shape)
    ages = [step * (i + 0.5) for i in range(int(12 * scale / step))]
    weight = [
        (a / scale) ** (shape - 1) * math.exp(-((a / scale) ** shape)) * (1 + growth) ** -a
        for a in ages
    ]
    half, run = sum(weight) / 2, 0.0
    for a, w in zip(ages, weight, strict=True):
        run += w
        if run >= half:
            return round(a, 1)


def age_summary(ages):
    """Median age with a distribution-free 95% interval, plus quartiles."""
    ages, n = sorted(ages), len(ages)
    if n < 6:
        raise ValueError("Too few ages")
    # Largest rank k whose binomial(n, 1/2) tail below k is at most 2.5%, in exact integers.
    k, term, tail, limit = 0, 1, 1, 2**n
    while 40 * tail <= limit:
        k += 1
        term = term * (n - k + 1) // k
        tail += term
    return {
        "n": n,
        "median": ages[n // 2] if n % 2 else (ages[n // 2 - 1] + ages[n // 2]) / 2,
        "median_95pct": [ages[k - 1], ages[n - k]],
        "quartiles": [ages[n // 4], ages[3 * n // 4]],
    }


def repairs(path, digest):
    import duckdb

    with path.open("rb") as data:
        if hashlib.file_digest(data, "sha256").hexdigest() != digest:
            raise ValueError("Changed repair file")
    with duckdb.connect(config={"threads": 3}) as db:
        db.execute((HERE / "robot-repairs.sql").read_text(), [str(path)])
        rows = db.execute(
            "SELECT robot, irobot, source, status, age, battery_text, problem FROM visits"
        )
        return repair_summary(rows.fetchall())


def repair_summary(rows):
    out, rates = {}, {}
    known = [r for r in rows if r[3] in OUTCOMES]
    for name, keep in (
        ("robots", lambda r: r[0]),
        ("irobot", lambda r: r[1]),
        ("other_vacuums", lambda r: not r[0]),
    ):
        group = [r for r in known if keep(r)]
        ended = [r for r in group if r[3] == "End of life"]
        out[name] = {
            "records": sum(map(bool, map(keep, rows))),
            "known_outcome": len(group),
            "end_of_life": len(ended),
            "end_of_life_pct": round(100 * len(ended) / len(group), 1),
            "age_all": age_summary([r[4] for r in rows if keep(r) and r[4] is not None]),
            "age_end_of_life": age_summary([r[4] for r in ended if r[4] is not None]),
        }
    for source in {r[2] for r in known}:
        other = [r[3] == "End of life" for r in known if r[2] == source and not r[0]]
        rates[source] = sum(other) / len(other) if other else None
    robots = [r for r in known if r[0]]
    matched = [r for r in robots if rates[r[2]] is not None]
    out["same_source"] = {
        "robots": len(matched),
        "end_of_life": sum(r[3] == "End of life" for r in matched),
        "expected_at_other_vacuum_rates": round(sum(rates[r[2]] for r in matched), 1),
    }
    bands = {"under 4": (0, 4), "4 to 6": (4, 7), "7 and over": (7, math.inf)}
    out["robot_end_of_life_by_age"] = {
        name: [
            sum(r[3] == "End of life" for r in robots if r[4] is not None and low <= r[4] < high),
            sum(r[4] is not None and low <= r[4] < high for r in robots),
        ]
        for name, (low, high) in bands.items()
    }
    described = [r for r in rows if r[0] and r[6]]
    out["battery_mentioned"] = [sum(r[5] for r in described), len(described)]
    return out


def check_ledgers(record, folder):
    """Match every part, material and mass on its page."""
    checked = 0
    for ledger in record["ledgers"]:
        pages = PdfReader(folder / f"{ledger['source']}.pdf").pages
        text = {p: flat(pages[p - 1].extract_text()) for p in {r[4] for r in ledger["rows"]}}
        for part, material, grams, _, page in ledger["rows"]:
            after = [
                piece.split()[0]
                for piece in text[page].split(f"{part} {material} ")[1:]
                if piece.split()
            ]
            if grams not in [float(x) for x in after if x.replace(".", "", 1).isdigit()]:
                raise ValueError(f"{ledger['name']} p. {page} lacks {part} at {grams} g")
            checked += 1
    if not checked:
        raise ValueError("Nothing checked")
    return checked


def summary(record):
    return {
        "ledgers": {x["name"]: reconcile(x) for x in record["ledgers"]},
        "cohorts": {x["name"]: cohort_bounds(x) for x in record["cohorts"]},
        "illustration_only": {
            "assumed": "Weibull life, shape 2, median 5 years",
            "new_cohort": {
                f"{n} robots, {y} years": illustrate(n, y) for n in (30, 200) for y in (0.5, 4, 8)
            },
            "median_age_at_failure_by_sales_growth": {
                f"{g:.0%}": seen_median(g) for g in (0, 0.15, 0.3)
            },
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sources", type=Path, help="Folder with the pinned PDFs")
    ap.add_argument("--repairs", type=Path, help="Pinned Open Repair Data CSV")
    args = ap.parse_args()
    record = json.loads(RECORD.read_text())
    out = summary(record)
    if args.repairs:
        out["repairs"] = repairs(args.repairs, record["repairs"]["sha256"])
    if args.sources:
        out["checked"] = check_sources(record, args.sources) | {
            "ledger_rows": check_ledgers(record, args.sources)
        }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
