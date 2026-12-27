"""Score frozen choices, test the role of estimated destinations and compare account vintages."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path

from market_calls import HERE, choose, digest, freeze
from market_data import FILES, load
from market_metrics import (
    Flow,
    delete_one,
    denominator,
    distance,
    market,
    overlap,
    ratio,
    reallocation,
    remove_one,
    reversal,
    score,
    strategy,
    summarize,
    supported,
    usd,
)
from market_selection import LOCK, amount, destination_inputs, selection

from data.evidence import read

OUT = HERE / "markets.json"
COMPUTER = "SI2"
YEARS = range(2005, 2026)
PRIMARY = (2015, 2020, 2025)


def verify_matrix(root, codes, rows):
    cells = defaultdict(dict)
    match = 0
    totals = []
    expected = {}
    for t, i, r, p, f, o, a, m, b, n, total in rows:
        k = r, p, f
        pane = cells[t, i]
        if k in pane or r not in codes or p not in codes | {"WL"}:
            raise ValueError("Duplicate or detached record")
        x = Flow(amount(o), amount(a), amount(b), m)
        if x.final is None or x.balanced is None or min(x.final, x.balanced) < 0:
            raise ValueError("Recheck support")
        pane[k] = x
        if n and i in (COMPUTER, "SH"):
            totals.append(abs(x.balanced - amount(total)))
            expected[t, i, r] = n
    for (y, i), pane in cells.items():
        if i not in (COMPUTER, "SH"):
            continue
        active = {r for r, p, f in pane if f == "M" and p == "WL"}
        for d in active:
            if expected[y, i, d] != len(active) or (d, "ROW", "M") not in pane:
                raise ValueError("Incomplete sum including rest of world")
        for (r, p, f), flow in pane.items():
            if f == "X" and r in ("US", "CN", "IN", "JP") and p not in ("WL", "ROW"):
                if flow.balanced != pane[p, r, "M"].balanced:
                    raise ValueError("Mirror mismatch")
                match += 1
    src = cells[2020, COMPUTER]
    x = {k: v.balanced for k, v in src.items() if k[2] == "X" or k[1] == "WL"}
    first, stats = destination_inputs(codes, x)
    if selection(root, first, stats) != read(LOCK) or denominator(src, market(src, codes)) != first:
        raise ValueError("Frozen base changed")
    if len(totals) < 8000 or match < 30000 or max(totals) > Q(201, 2 * 10**6):
        raise ValueError("Counts or rounding beyond printed-dollar precision")
    return cells, {
        "projected": len(rows),
        "projection_digest": digest(rows),
        "mirrors": match,
        "totals": len(totals),
        "max_gap_usd": usd(max(totals)),
    }


def objectives(first, last, budget=10):
    """Compare absolute, percentage and frequency objectives on the same selections."""
    points = score(first, last)
    backward = score(first, last, True)
    a, b = choose(first, budget).values()
    if (
        any(d not in points or first[d][0] <= 0 for d in a + b)
        or len(a) != budget
        or len(b) != budget
    ):
        return None

    def vector(sel):
        total = sum(points[d] for d in sel)
        sales = sum(first[d][0] for d in sel)
        return [
            total,
            total / sales,
            sum(points[d] / first[d][0] for d in sel) / budget,
            sum(points[d] / first[d][2] for d in sel) / budget,
            Q(sum(points[d] > 0 for d in sel), budget),
            sum(backward[d] for d in sel),
        ]

    left, right = vector(a), vector(b)
    return {
        "pairs": [list(map(ratio, p)) for p in zip(left, right, strict=True)],
        "signs": [(x > y) - (x < y) for x, y in zip(left, right, strict=True)],
    }


def comparisons(t, codes):
    out = {}
    for other in ("CN", "IN", "JP"):
        base = {y: denominator(cells, market(cells, codes, y=other)) for y, cells in t.items()}
        trials = {str(y): objectives(base[y - 5], base[y]) for y in range(2010, 2026)}
        good = [v["signs"] for v in trials.values() if v]
        if not good:
            raise ValueError("Empty comparison")
        out[other] = {
            "scored": len(good),
            "wins_ties_losses": [
                [v.count(1), v.count(0), v.count(-1)] for v in zip(*good, strict=True)
            ],
            "last": trials["2025"],
        }
    return out


def exposure(cells, codes):
    t = {y: cells[y, COMPUTER] for y in YEARS}
    b = {y: denominator(t[y], market(t[y], codes)) for y in YEARS}
    if any(set(market(t[y], codes)) != b[y].keys() for y in PRIMARY):
        raise ValueError("Unexpected product population")
    if b[2015].keys() != b[2025].keys() or b[2020].keys() != b[2025].keys():
        raise ValueError("Intersect before comparing")
    summary = {str(y): summarize(t[y], b[y]) for y in YEARS}
    # Only compare alternative products, methods and exporters on matching markets.
    other = {}
    for label, kind, x, z, field in (
        ("rights", "SH", "US", "CN", "balanced"),
        ("final", COMPUTER, "US", "CN", "final"),
        ("india", COMPUTER, "US", "IN", "balanced"),
        ("japan", COMPUTER, "US", "JP", "balanced"),
    ):
        subsets = {y: market(cells[y, kind], codes, x, z, field) for y in PRIMARY}
        common = set.intersection(*(set(v) for v in [*subsets.values(), b[2025]]))
        other[label] = {
            str(y): summarize(cells[y, kind], {d: subsets[y][d] for d in common}, x, z, field)
            for y in PRIMARY
        }
        if common != b[2025].keys():
            other[label]["comparison"] = summarize(t[2025], {d: b[2025][d] for d in common})
    # Use same reporters as in the main tests, then isolate calculation support.
    support = {
        y: {d for d in b[y] if all(supported(t[y], s, d) for s in ("US", "CN"))} for y in YEARS
    }
    report_counts = {
        str(y): {
            "export": [
                sum(t[y][s, d, "X"].reported is not None for d in b[y]) for s in ("US", "CN")
            ],
            "import": [
                sum(t[y][d, s, "M"].reported is not None for d in b[y]) for s in ("US", "CN")
            ],
            "china_methods": dict(sorted(Counter(t[y]["CN", d, "X"].method for d in b[y]).items())),
            "joint_continuous": len(support[y] & support.get(y - 5, set())),
        }
        for y in YEARS
    }
    locked = {d for d in b[2025] if supported(t[2025], "CN", d)}
    early_u, early_c, _, early_score = overlap(b[2015])
    stress = {
        "keep": len(locked),
        "sharp": {
            str(y): {
                k: reallocation(
                    b[y], {d for d in b[y] if supported(t[y], "CN", d)}, kind, details=True
                )
                for k, kind in (("usd_millions", False), ("share", True))
            }
            for y in PRIMARY
        },
        "to_half": distance(b[2025], locked, Q(1, 2)),
        "to_2015": distance(b[2025], locked, early_score / (early_u * early_c)),
        "single_omissions": remove_one(t[2025], b[2025]),
        "decision": reversal(b[2020], b[2025], locked),
    }
    points = score(b[2020], b[2025])
    overlap_both = support[2020] & support[2025]
    observed = {d: points[d] for d in overlap_both}
    # Restrict scoring to destinations supported on both sides in both periods.
    screen = {
        "primary": strategy(b[2020], points),
        "reverse": strategy(b[2020], score(b[2020], b[2025], True)),
        "reported": strategy(b[2020], observed),
        "budgets": {str(k): strategy(b[2020], points, k) for k in (3, 5, 15, 20, 40, 80)},
        "delete_one": delete_one(b[2020], points),
        "five_years": {
            str(y): strategy(b[y - 5], score(b[y - 5], b[y])) for y in range(2010, 2025)
        },
    }
    return {
        "si2": summary,
        "other": other,
        "support": report_counts,
        "screen": screen,
        "stress": stress,
        "objectives": comparisons(t, codes),
    }


def national(cells):
    out = {}
    for i in ("S", "SI", "SI2", "SH"):
        for r in ("US", "CN"):
            for f in ("X", "M"):
                v = cells[2025, i][r, "WL", f]
                out["-".join((r, i, f))] = [
                    usd(v.reported) if v.reported is not None else None,
                    usd(v.final),
                    usd(v.balanced),
                    v.method,
                ]
    return out


def raw(root, cache=None):
    codes, rows = load(root, cache)
    cells, shape = verify_matrix(root / "services-markets/work", codes, rows)
    return {"matrix": shape, "world_2025": national(cells), **exposure(cells, codes)}


def share(s):
    u, c = s["matched_total_usd"]
    return Q(s["share_numerator"], u * c)


def mark(condition, ready):
    if not ready:
        return "open"
    return "supported" if condition else "failed"


def rebuild(results):
    plan = freeze()
    lock = read(LOCK)
    if plan != read(HERE / "markets-lock.json") or lock["protocol"] != plan["prediction_sha256"]:
        raise ValueError("Protocol changed")
    for key, sha in lock["source_sha256"].items():
        if read(FILES)["documents"][key]["sha256"] != sha:
            raise ValueError("Sources changed")
    last = results["si2"]["2025"]
    early = results["si2"]["2015"]
    latest = last["thirds"] >= 180 and min(last["direct_usd"]) > 0
    prior = early["thirds"] >= 180 and min(early["direct_usd"]) > 0
    overlap_usd = last["overlap_usd"]
    rule = results["screen"]["primary"]
    comp = rule["overlap_sales_best"]
    if round(comp[0] - comp[1], 6) != rule["difference"]:
        raise ValueError("Check precision")
    marks = [
        mark(overlap_usd > 10 * last["direct_usd"][0], latest),
        mark(share(last) > Q(1, 2), latest),
        mark(share(last) > share(early), latest and prior),
        mark(2 * last["report_overlap_usd"] < overlap_usd, latest and overlap_usd > 0),
        mark(
            comp[0] > comp[1],
            not any(rule["missing"])
            and rule["paired"] >= 180
            and rule["total"] > 0
            and lock["count"] == 10,
        ),
    ]
    if marks[-1] != rule["call"]:
        raise ValueError("Rounded decision changed")
    q = results["stress"]["decision"]
    cert = {
        "2015": [*early["matched_total_usd"], early["share_numerator"]],
        "2025": [*last["matched_total_usd"], last["share_numerator"]],
        "comparison": [overlap_usd, last["direct_usd"][0], last["report_overlap_usd"]],
        "rule": [round(a * 10**6) for a in comp],
        "thresholds": [val for pair in q["proof"] for val in pair] + [q["first_whole_dollar_win"]],
    }
    return {
        "prediction": plan["prediction_sha256"],
        "selection": lock["selection_sha256"],
        "decisions": marks,
        "certificates": cert,
        "inputs": results,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    p.add_argument("--cache", type=Path)
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    if not args.root and (args.cache or args.write):
        p.error("Need private inputs")
    res = rebuild(raw(args.root, args.cache) if args.root else read(OUT)["inputs"])
    if args.write:
        args.write.write_text(json.dumps(res, indent=2) + "\n")
    elif res != read(OUT):
        raise ValueError("Market results changed")
    print(
        f"SI2, {res['inputs']['screen']['primary']['paired']} paired markets, "
        f"{Counter(res['decisions'])}"
    )


if __name__ == "__main__":
    main()
