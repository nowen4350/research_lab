"""Score the committed review lists against the held-out publication window."""

import argparse
import json
from fractions import Fraction
from math import comb
from pathlib import Path

from funding_review import BUDGET, SEAL, TEST, missing, plan
from grant_study import HERE, attach_years, bind, catalog, digest, save


def interval(n, hits, budget):
    """Central 95% quantiles for a uniform selection without replacement."""
    if not (0 <= hits <= n and 1 <= budget <= n):
        raise ValueError("Invalid population or review budget")
    total = comb(n, budget)
    cumulative = 0
    bounds = []
    for x in range(max(0, budget - (n - hits)), min(hits, budget) + 1):
        cumulative += comb(hits, x) * comb(n - hits, budget - x)
        while len(bounds) < 2 and 40 * cumulative >= (1, 39)[len(bounds)] * total:
            bounds.append(x)
    if cumulative != total or len(bounds) != 2:
        raise ValueError("Incomplete probability mass")
    return bounds


def score(choices, gaps, undated, budget=BUDGET):
    rows = choices["forecasts"]
    pred = {key: Fraction(a, b) for key, _, a, b in rows}
    n = len(pred)
    if len(rows) != n or not (gaps | undated) <= pred.keys():
        raise ValueError("Labels or forecasts outside the frozen cohort")
    pooled = Fraction(*choices["pooled"])
    expectation = Fraction(budget * len(gaps), n)

    def estimate(probabilities):
        error = sum((p - int(key in gaps)) ** 2 for key, p in probabilities.items())
        return {
            "mean": round(float(sum(probabilities.values()) / n), 8),
            "brier": round(float(error / n), 8),
        }

    def selection(rule):
        picked = set(choices[rule])
        if len(picked) != budget or len(choices[rule]) != budget or not picked <= pred.keys():
            raise ValueError("Invalid selection")
        hits = len(picked & gaps)
        return {
            "hits": hits,
            "possible_losses": len(picked & gaps & undated),
            "gain_over_uniform": round(float(hits - expectation), 4),
        }

    grouped = selection("grouped")
    largest = selection("largest")
    return {
        "candidates": n,
        "budget": budget,
        "persistent": len(gaps),
        "observed_rate": round(len(gaps) / n, 8),
        "with_undated": len(undated),
        "persistent_with_undated": len(gaps & undated),
        "uniform": {
            "expected": round(float(expectation), 4),
            "central_95": interval(n, len(gaps), budget),
        },
        "grouped": grouped,
        "largest": largest,
        "overlap": len(set(choices["largest"]) & set(choices["grouped"])),
        "success": grouped["hits"] >= expectation + 5 and grouped["hits"] >= largest["hits"],
        "probabilities": {
            "pooled": estimate(dict.fromkeys(pred, pooled)),
            "grouped": estimate(pred),
        },
    }


def grade(root):
    raw = SEAL.read_bytes()
    choices, seal = plan(root, expected=json.loads(raw))
    with catalog.connect() as db:
        _, data = bind(db, root, TEST, reference=seal["inputs"])
        attach_years(db, data)
        gaps = set(missing(db, TEST, 5))
        unknown = db.execute("""
            SELECT DISTINCT project FROM pairs LEFT JOIN paper_years USING (pmid)
            WHERE pub_year IS NULL
        """).fetchall()
    screened = {r[0] for r in choices["forecasts"]}
    result = score(choices, gaps, {r[0] for r in unknown} & screened)
    return {"commitment_sha256": digest(raw), **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", type=Path)
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = grade(args.root)
    if args.check:
        expected = json.loads((HERE / "transfer-v1.json").read_bytes())
        if result != expected:
            raise ValueError("Changed review results")
        w2, w5 = json.loads((HERE / "fy2019-v1.json").read_bytes())["windows"]
        if (
            result["candidates"] != w2["no_link"]
            or result["persistent"] != w5["no_link"]
            or result["with_undated"] != w2["unresolved"]
            or result["persistent_with_undated"] != w5["unresolved"]
        ):
            raise ValueError("Review disagrees with independent follow-up counts")
    if args.record:
        save(args.record, (json.dumps(result, indent=2) + "\n").encode())
    print(result["candidates"], "candidates", result["persistent"], "gaps", result["grouped"])


if __name__ == "__main__":
    main()
