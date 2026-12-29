"""Check the dated tariff rankings against the two official 2019 annexes."""

import argparse
import json
import logging
from collections import Counter, defaultdict
from fractions import Fraction as F
from math import comb, lcm
from pathlib import Path
from random import Random

from tariff_choice import weights
from tariff_inputs import HERE, TRAIN, china, verify
from tariff_rank import SEAL, check, hashes, predict

RESULTS = HERE / "target-results.json"


def margin(a, b):
    return (a > b) - (a < b)


def constraints(yes, no):
    """Intersect tariff_choice intervals across all announced products."""
    lo, hi = F(0), None
    alternatives = [(r["scores"]["trade"], -r["exposure"]) for r in no]
    for row in yes:
        bounds = weights((row["scores"]["trade"], -row["exposure"]), alternatives)
        if bounds is None:
            return False
        left, right = bounds
        lo = max(lo, left)
        if right is not None:
            hi = right if hi is None else min(hi, right)
    return hi is None or hi >= lo


def inverse(groups):
    """Exact sweep of score crossings. A tie gets half, the mean of its neighbors."""
    counts = Counter()
    for (chapter, _), (yes, no) in groups.items():
        counts[chapter] += len(yes) * len(no)
    common = lcm(*counts.values())
    denominator = 2 * common * len(counts)
    zero = right = dominated = possible = 0
    events = Counter()
    for (chapter, _), (yes, no) in groups.items():
        unit = common // counts[chapter]
        possible += constraints(yes, no)
        for a in yes:
            for b in no:
                diff = a["scores"]["trade"] - b["scores"]["trade"]
                delta = a["exposure"] - b["exposure"]
                dominated += diff < 0 and delta <= 0
                zero += unit * (1 + margin(diff, 0))
                right += unit * (1 + margin(diff or delta, 0))
                if diff * delta < 0:
                    events[F(-diff, delta)] += 2 * unit * margin(delta, 0)
    best = max(zero, right)
    for point in sorted(events):
        right += events[point]
        best = max(best, right)
    return {
        "strata": len(groups),
        "feasible_separately": possible,
        "dominated_pairs": dominated,
        "positive_crossings": len(events),
        "trade": round(zero / denominator, 8),
        "ceiling": round(best / denominator, 8),
        "gain": round((best - zero) / denominator, 8),
    }


def matched(rows, outcome, history):
    groups = defaultdict(lambda: ([], []))
    for row in rows:
        if outcome == "timing" and not row["named"]:
            continue
        key = row["hs"][:2], row["hit"] if history else None
        groups[key][row["named" if outcome == "named" else "early"]].append(row)
    return {k: (yes, no) for k, (no, yes) in groups.items() if yes and no}


def sensitivity(chapters, base):
    differences = [c["politics"] - c[base] for c in chapters]
    n = len(chapters)
    if n < 2:
        raise ValueError("Too few informative chapters")
    rng = Random(301)
    draws = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(5000))
    omitted = [(sum(differences) - d) / (n - 1) for d in differences]
    mean = sum(differences) / n
    return {
        "gain": round(mean, 8),
        "resampled": [round(draws[i], 8) for i in (124, 4874)],
        "omit_one": [round(v, 8) for v in (min(omitted), max(omitted))],
        "better_same_worse": [sum(margin(x, 0) == k for x in differences) for k in (1, 0, -1)],
        "passes": mean >= 0.01 and draws[124] > 0,
    }


def evaluate(groups):
    counts = Counter()
    points = defaultdict(Counter)
    products = 0
    for (chapter, _), (yes, no) in groups.items():
        products += len(yes) + len(no)
        counts[chapter] += len(yes) * len(no)
        counter = points[chapter]
        for a in yes:
            for b in no:
                for name, v in a["scores"].items():
                    counter[name] += 1 + margin(v, b["scores"][name])
                counter["previous"] += 1 + margin(a["hit"], b["hit"])
    names = sorted(next(iter(points.values())))
    chapters = [{k: points[h][k] / (2 * counts[h]) for k in names} for h in sorted(points)]
    pairs = sum(counts.values())
    return {
        "chapters": len(chapters),
        "products": products,
        "pairs": pairs,
        "equal": {k: round(sum(c[k] for c in chapters) / len(chapters), 8) for k in names},
        "pooled": {k: round(sum(c[k] for c in points.values()) / (2 * pairs), 8) for k in names},
        "vs_trade": sensitivity(chapters, "trade"),
        "vs_main": sensitivity(chapters, "main"),
    }


def resolve(predictions, sept, dec):
    if sept & dec:
        raise ValueError("Duplicate national lines")
    early, late = ({code[:6] for code in annex} for annex in (sept, dec))
    rows = [
        dict(r, named=int(r["hs"] in early or r["hs"] in late), early=int(r["hs"] in early))
        for r in predictions
    ]
    coverage = {}
    for name, menu in [("all", early | late), ("sample", {r["hs"] for r in rows})]:
        coverage[name] = {
            "named": len(menu & (early | late)),
            "early": len(menu & early),
            "deferred_only": len(menu & (late - early)),
            "both": len(menu & early & late),
        }
    return rows, coverage


def crosstab(rows):
    result = {}
    for name, rule in [
        ("us_early_only", lambda r: r["us"][1:] == [1, 0]),
        ("us_late_only", lambda r: r["us"][1:] == [0, 1]),
        ("us_both", lambda r: r["us"][1:] == [1, 1]),
        ("us_neither", lambda r: r["us"][1:] == [0, 0]),
        ("previous", lambda r: r["hit"]),
        ("new", lambda r: not r["hit"]),
    ]:
        group = [r for r in rows if rule(r)]
        result[name] = {
            "eligible": len(group),
            "named": sum(r["named"] for r in group),
            "early": sum(r["early"] for r in group),
        }
    return result


def agreements(labels, sizes):
    """Equal-label pairs in contiguous blocks."""
    count = offset = 0
    for n in sizes:
        k = sum(labels[offset : offset + n])
        count += comb(n, 2) - k * (n - k)
        offset += n
    return count


def certificates(edges):
    """Disjoint pairs and a vertex cover with identical cardinality."""
    owner = {}

    def augment(i, seen):
        for j in edges[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or augment(owner[j], seen):
                owner[j] = i
                return True
        return False

    for i in edges:
        augment(i, set())
    # Follow alternating paths from unmatched listed products.
    left = set(edges) - set(owner.values())
    pending = list(left)
    right = set()
    while pending:
        for j in edges[pending.pop()]:
            right.add(j)
            if owner[j] not in left:
                left.add(owner[j])
                pending.append(owner[j])
    marks = (set(edges) - left) | right
    pairs = {(i, j) for j, i in owner.items()}
    if (
        len({x for pair in pairs for x in pair}) != 2 * len(pairs)
        or any(j not in edges[i] for i, j in pairs)
        or any(i not in marks and j not in marks for i in edges for j in edges[i])
        or len(marks) != len(pairs)
    ):
        raise ValueError("Invalid disjoint-pair or cover certificate")
    return pairs, marks


def swaps(rows, signatures):
    by_key = defaultdict(lambda: ([], []))
    for row in rows:
        hs = row["hs"]
        by_key[hs[:4], signatures[hs]][row["named"]].append(row)
    edges = defaultdict(list)
    comparisons = 0
    for no, yes in by_key.values():
        comparisons += len(no) * len(yes)
        for a in yes:
            for b in no:
                if a["scores"]["trade"] < b["scores"]["trade"] and a["exposure"] <= b["exposure"]:
                    edges[a["hs"]].append(b["hs"])
    pairs, marks = certificates(edges)
    return {
        "swaps": comparisons,
        "violations": sum(map(len, edges.values())),
        "families_with_violations": len({i[:4] for i in edges}),
        "disjoint": len(pairs),
        "cover": len(marks),
    }


def family_test(rows, signatures):
    """Exploratory. Shuffle labels within a chapter and identical list history."""
    groups = defaultdict(list)
    families = defaultdict(list)
    for r in sorted(rows, key=lambda x: x["hs"]):
        hs = r["hs"]
        groups[hs[:2], signatures[hs]].append((hs[:4], r["named"]))
        families[hs[:4]].append(r["named"])
    repeated = [v for v in families.values() if len(v) > 1]
    rng = Random(301)
    draws = [0] * 1999
    by_chapter = defaultdict(lambda: [0, 0, 0])
    informative = 0
    for (chapter, _), group in groups.items():
        sizes = list(Counter(h for h, _ in group).values())
        n = len(group)
        count = sum(comb(s, 2) for s in sizes)
        labels = [v for _, v in group]
        k = sum(labels)
        if not count or k == 0 or k == n:
            continue
        informative += 1
        c = by_chapter[chapter]
        c[0] += count
        c[1] += agreements(labels, sizes)
        c[2] += count * F(comb(n, 2) - k * (n - k), comb(n, 2))
        for i in range(len(draws)):
            rng.shuffle(labels)
            draws[i] += agreements(labels, sizes)
    total, observed, expected = map(sum, zip(*by_chapter.values(), strict=True))
    draws.sort()
    excess = [
        (observed - y - expected + z) / (total - x) for x, y, z in by_chapter.values() if x < total
    ]
    return {
        "exceptions": swaps(rows, signatures),
        "multi_product_families": len(repeated),
        "mixed_families": sum(0 < sum(g) < len(g) for g in repeated),
        "minimum_errors_if_indivisible": sum(min(sum(g), len(g) - sum(g)) for g in repeated),
        "strata": informative,
        "chapters": len(by_chapter),
        "pairs": total,
        "same": observed,
        "expected": round(float(expected / total), 8),
        "shuffle_interval": [draws[49], draws[1949]],
        "shuffles_at_least_observed": sum(x >= observed for x in draws),
        "omit_one_excess": [round(float(v), 8) for v in (min(excess), max(excess))],
    }


def diagnostics(root, rows):
    # Compare to the same number of listed sublines in each of the six 2018 annexes.
    annexes = [
        Counter(x[:6] for x in china(root / (name + ".pdf"), n)) for name, n in TRAIN.items()
    ]
    detail = {r["hs"]: tuple(a[r["hs"]] for a in annexes) for r in rows}
    if any(any(detail[r["hs"]]) != r["hit"] for r in rows):
        raise ValueError("Prior annex reconstruction disagrees")
    return {
        "history": family_test(rows, {r["hs"]: r["hit"] for r in rows}),
        "annex_counts": family_test(rows, detail),
    }


def score(root, receipt, predictions):
    check(receipt, predictions)
    verify(root, outcomes=True)
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    rows, coverage = resolve(
        predictions, china(root / "sept19.pdf", 1717), china(root / "dec19.pdf", 3361)
    )
    results = {"sha256": receipt["sha256"], "coverage": coverage, "cross": crosstab(rows)}
    for history, label in ((True, "matched"), (False, "unmatched")):
        results[label] = {
            key: evaluate(matched(rows, key, history)) for key in ("named", "early", "timing")
        }
    results["inverse"] = inverse(matched(rows, "named", True))
    results["exploratory"] = diagnostics(root, rows)
    return results


def validate(data):
    seal = json.loads(SEAL.read_text())
    if data["sha256"] != seal["sha256"] or seal["files"] != hashes():
        raise ValueError("Seal mismatch")
    sample = data["coverage"]["sample"]
    if sample["early"] + sample["deferred_only"] != sample["named"]:
        raise ValueError("Timing counts")
    for labels in (["previous", "new"], ["us_early_only", "us_late_only", "us_both", "us_neither"]):
        for key, num in {
            "eligible": seal["sample"]["products"],
            "named": sample["named"],
            "early": sample["early"],
        }.items():
            if sum(data["cross"][k][key] for k in labels) != num:
                raise ValueError("Margins disagree")
    for label in ("matched", "unmatched"):
        for outcome in ("named", "early", "timing"):
            s = data[label][outcome]
            if min(s["pairs"], s["chapters"], s["products"]) <= 0:
                raise ValueError("Empty comparison")
            for method in ("equal", "pooled"):
                if not all(0 <= v <= 1 for v in s[method].values()):
                    raise ValueError("Invalid proportion")
                if label == "matched" and s[method]["previous"] != 0.5:
                    raise ValueError("Failed to match")
            for name in ("trade", "main"):
                if abs(s["equal"]["politics"] - s["equal"][name] - s["vs_" + name]["gain"]) > 2e-8:
                    raise ValueError("Invalid gain")
    inv = data["inverse"]
    primary = data["matched"]["named"]
    if (
        inv["trade"] != primary["equal"]["trade"]
        or inv["ceiling"] < inv["trade"]
        or abs(inv["ceiling"] - inv["trade"] - inv["gain"]) > 2e-8
        or inv["dominated_pairs"] > primary["pairs"]
    ):
        raise ValueError("Inconsistent inverse test")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    args = cli.parse_args()
    result = json.loads(RESULTS.read_text())
    validate(result)
    if args.root:
        root = args.root / "tariff-test/v1"
        rebuilt = score(root, *predict(root))
        if result != rebuilt:
            raise ValueError("Aggregate results differ")
        print("23 inputs verified, prediction digest and six comparisons reproduced")
    primary = result["matched"]["named"]
    print("Primary test:", primary["pairs"], "pairs in", primary["chapters"], "chapters")


if __name__ == "__main__":
    main()
