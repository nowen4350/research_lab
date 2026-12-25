"""Hold procurement volume constant and compare the broader US employer base."""

import csv
from collections import defaultdict
from fractions import Fraction
from statistics import median

from openpyxl import load_workbook

FACTORY = ("31", "32", "33")


def by_prior(n):
    return max(k for k in (10, 20, 50, 100, 250, 500) if k <= n)


def bridge(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        records = list(wb.worksheets[0].values)
    finally:
        wb.close()
    if (records[2][0], records[2][2]) != ("2022 NAICS Code", "2017 NAICS Code"):
        raise ValueError("Check NAICS direction")
    forward = defaultdict(set)
    reverse = defaultdict(set)
    for row in records[3:]:
        new, old = str(row[0]), str(row[2])
        if any(len(code) != 6 or not code.isdigit() for code in (old, new)):
            raise ValueError("Check industry identifier")
        forward[old].add(new)
        reverse[new].add(old)
    same = {n for n in forward if n.startswith(FACTORY) and forward[n] == {n} and reverse[n] == {n}}
    return same


def benchmark(root):
    same = bridge(root / "codemap.xlsx")
    result = defaultdict(dict)
    labels = {"01": "01: Total", "33": "06: <20", "37": "19: <500"}
    with (root / "susb.txt").open(encoding="latin1", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        k = r["NAICS"]
        band = r["ENTRSIZE"]
        if r["STATE"] != "00" or k not in same or band not in labels:
            continue
        if r["ENTRSIZEDSCR"] != labels[band] or band in result[k]:
            raise ValueError("Duplicate or redefined enterprise bracket")
        result[k][band] = int(r["FIRM"]) if r["FIRM"].isdecimal() else None
    counts = {k: t for k, t in result.items() if t.get("01")}
    for t in counts.values():
        if any(v is not None and not 0 <= v <= t["01"] for v in t.values()):
            raise ValueError("Inconsistent head count")
    if not counts:
        raise ValueError("No employer counts")
    return (
        same,
        counts,
        {
            "rows": len(rows),
            "bridge": len(same),
            "national": len(counts),
            "under20": sum(t.get("33") is not None for t in counts.values()),
            "thin": sum(t["01"] <= 50 for t in counts.values()),
        },
    )


def count_fewer(few, many):
    if not few or not many:
        raise ValueError("No overlap in bin")
    return sum((1 if a == b else 2 * int(a < b)) for a in few for b in many)


def select(codes, same, counts):
    """One observation per pair. Two stable arms, omitting changes in class."""
    both = [r for r in codes if r["prior"] >= 10 and (r["later"] or 0) >= 10]
    stable = [r for r in both if (r["sellers"] <= 3) == (r["later_sellers"] <= 3)]
    manu = [r for r in stable if r["code"][-6:].startswith(FACTORY)]
    unchanged = [r for r in manu if r["code"][-6:] in same]
    rows = []
    for r in unchanged:
        k = r["code"][-6:]
        if k in counts:
            t = counts[k]
            rows.append(
                {
                    "industry": k,
                    "bin": by_prior(r["prior"]),
                    "few": r["sellers"] <= 3,
                    "number": t["01"],
                    "small": t.get("33"),
                    "via": r["via_us"] > 0,
                    "proc": 2 * r["small"] > r["prior"],
                    "twice": r["via_us"] > 0 and (r["later_via"] or 0) > 0,
                    "both_small": 2 * r["small"] > r["prior"] and 2 * r["later_small"] > r["later"],
                }
            )
    return rows, {
        "eligible": len(both),
        "stable_class": len(stable),
        "manufacturing": len(manu),
        "unchanged": len(unchanged),
        "with_firms": len(rows),
    }


def assess(rows, collapse=False):
    bins = defaultdict(lambda: [[], []])
    for r in rows:
        bins[r["bin"]][int(not r["few"])].append(r)
    support = [[], []]
    detail = []
    total = Fraction()
    for key, (a, b) in sorted(bins.items()):
        if collapse:
            a, b = ({r["industry"]: r for r in arm}.values() for arm in (a, b))
        rec = {"volume": key, "few": len(a), "many": len(b)}
        if a and b:
            support[0].extend(a)
            support[1].extend(b)
            wins = count_fewer([r["number"] for r in a], [r["number"] for r in b])
            total += Fraction(wins, 2 * len(b))
            rec.update(twice_points=wins)
        detail.append(rec)
    return support, detail, total / len(support[0]) if support[0] else None


def summarize(rows):
    ns = [r["number"] for r in rows]
    usable = [r for r in rows if r["small"] is not None]
    tiny = [r for r in usable if 2 * r["small"] > r["number"]]
    return {
        "pairs": len(ns),
        "industries": len({r["industry"] for r in rows}),
        "median_firms": median(ns) if ns else None,
        "at_most_50": sum(n <= 50 for n in ns),
        "size_covered": len(usable),
        "tiny_majority": len(tiny),
        "prior_small": sum(r["proc"] for r in rows),
        "small_and_tiny": sum(r["proc"] for r in tiny),
        "small_via": sum(r["proc"] and r["via"] for r in rows),
        "both_periods": sum(r["both_small"] and r["twice"] for r in rows),
        "tiny_small_via": sum(r["proc"] and r["via"] for r in tiny),
        "thin_small_via": sum(r["proc"] and r["via"] and r["number"] <= 50 for r in rows),
    }


def build(root, codes):
    same, counts, data = benchmark(root)
    rows, scope = select(codes, same, counts)
    (a, b), bins, score = assess(rows)
    few, many = summarize(a), summarize(b)
    status = (
        "open"
        if min(few["industries"], many["industries"]) < 10
        else ("pass" if score > Fraction(1, 2) else "fail")
    )
    small = assess(rows, True)[2]
    omissions = [
        assess([r for r in rows if r["industry"] != k])[2]
        for k in sorted({r["industry"] for r in rows})
    ]
    valid = [x for x in omissions if x is not None]

    def output(n):
        return round(float(n), 9) if n is not None else None

    return {
        "census": data,
        "stages": scope,
        "few": few,
        "many": many,
        "bins": bins,
        "score": output(score),
        "exact": str(score) if score is not None else None,
        "collapsed": output(small),
        "decision": status,
        "deletions": {
            "total": len(omissions),
            "supported": len(valid),
            "min": output(min(valid, default=None)),
            "max": output(max(valid, default=None)),
        },
    }
