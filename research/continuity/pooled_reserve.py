"""Retrospective allocation with leave-country-out empirical Bayes priors.

Score every decision including unknown outcomes. No country ranking leaves the run.
"""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

from annual_mines import conflicts, mines, risk_set

from data.evidence import anchors

HERE = Path(__file__).parent
STRENGTHS = (2, 10, 40)


def observations(root):
    flags = conflicts(root)[1]["internal"]
    panel, info = mines(root)
    if len(info["families"]) != 14:
        raise ValueError("Changed mineral coverage")
    for iso, gw, table, year, prior, qty, prev in risk_set(panel):
        label = None if qty is None else int(5 * qty <= 4 * prev)
        yield year, iso, table, prior, (year - 1, gw) in flags, label


def predict(rows, with_conflict):
    # Train on earlier outcomes only. Peers exclude all local observations.
    local = defaultdict(Counter)
    overall = defaultdict(Counter)
    later = defaultdict(list)
    for year, iso, table, prior, flag, y in rows:
        group = table, prior, flag and with_conflict
        if year <= 2014:
            if y is not None:
                overall[group][y] += 1
                local[iso, group][y] += 1
        else:
            later[year].append((group, iso, y))
    for year, cases in sorted(later.items()):
        scores = defaultdict(list)
        for group, iso, _ in cases:
            own = local[iso, group]
            others = overall[group] - own
            p = F(others[1] + 1, others.total() + 2)
            scores["local"].append(F(own[1] + 1, own.total() + 2))
            scores["pooled"].append(F(overall[group][1] + 1, overall[group].total() + 2))
            for w in STRENGTHS:
                scores[f"partial{w}"].append((own[1] + w * p) / (own.total() + w))
        yield (
            year,
            [y for _, _, y in cases],
            scores,
            [local[iso, group].total() for group, iso, _ in cases],
        )


def reserve(scores, budget):
    """Exact continuous LP. Split cutoff ties evenly without looking at outcomes."""
    if not 0 < budget <= len(scores):
        raise ValueError("Invalid budget")
    price = sorted(scores, reverse=True)[budget - 1]
    tie = F(budget - sum(v > price for v in scores), scores.count(price))
    x = [tie if v == price else F(v > price) for v in scores]
    dual = price * budget + sum(max(v - price, 0) for v in scores)
    if price < 0 or sum(x) != budget or sum(v * a for v, a in zip(scores, x, strict=True)) != dual:
        raise ValueError("Allocation or its upper bound failed")
    return x


def summary(data, *, expected_known=4530):
    stats = defaultdict(Counter)
    totals = Counter()
    schedules = {}
    for flag in (False, True):
        for year, labels, scores, counts in predict(data, flag):
            if not flag:
                totals["years"] += 1
                totals["decisions"] += len(labels)
                totals["missing"] += labels.count(None)
                totals["drops"] += labels.count(1)
                sparse = [n < 5 and y is not None for n, y in zip(counts, labels, strict=True)]
                totals["sparse"] += sum(sparse)
                schedules[year] = sparse
            for name, values in scores.items():
                key = name + ("_flag" if flag else "")
                stats[key]["squared"] += sum(
                    (v - y) ** 2 for v, y in zip(values, labels, strict=True) if y is not None
                )
                stats[key]["thin"] += sum(
                    (v - y) ** 2
                    for v, y, thin in zip(values, labels, schedules[year], strict=True)
                    if thin
                )
                for pct in (5, 10, 20):
                    budget = len(labels) * pct // 100
                    if key == "local":
                        totals[f"budget{pct}"] += budget
                    x = reserve(values, budget)
                    for a, y in zip(x, labels, strict=True):
                        if y is None:
                            stats[key][f"unknown{pct}"] += a
                        elif y:
                            stats[key][f"covered{pct}"] += a
                    if name.startswith("partial"):
                        if not flag:
                            schedules[name, year, pct] = x
                            continue
                        old = schedules[name, year, pct]
                        diff = [v - u for v, u in zip(x, old, strict=True)]
                        stats[key][f"moved{pct}"] += sum(abs(a) for a in diff) / 2
                        for sign, extreme in (("low", min), ("high", max)):
                            stats[key][f"{sign}{pct}"] += sum(
                                extreme(a, 0) if y is None else a * y
                                for a, y in zip(diff, labels, strict=True)
                            )
    n = totals["decisions"] - totals["missing"]
    if n != expected_known or totals["years"] != 10:
        raise ValueError("Check historical panel")
    for s in stats.values():
        s["brier"] = s.pop("squared") / n
        s["brier_sparse"] = s.pop("thin") / totals["sparse"]
    return {
        "totals": dict(totals),
        "scores": {
            k: {j: round(float(v), 8) for j, v in sorted(s.items())}
            for k, s in sorted(stats.items())
        },
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    page = root.parent / "pooling" / "nonstate.html"
    doc = json.loads((HERE / "pooling-inputs.json").read_bytes())["documents"][page.name]
    if hashlib.sha256(page.read_bytes()).hexdigest() != doc["sha256"]:
        raise ValueError("Changed ACLED context")
    anchors(page, doc)
    result = summary(list(observations(root)))
    target = HERE / "pooled_reserve.json"
    if sys.argv[2:] == ["--write"]:
        target.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    if result != json.loads(target.read_bytes()):
        raise SystemExit("Historical allocation result changed")
    print(result["totals"])
    for name, s in result["scores"].items():
        print(name, s["brier"], s["covered10"], s.get("low10"), s.get("high10"))
