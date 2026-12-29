"""Exploratory adversarial checks on units of selection and identification."""

from collections import Counter
from math import comb, prod
from statistics import fmean

from retaliation_score import group, join, mean, menu, partitions, ranks, rate


def twice(a, b):
    return (a > b) - (a < b) + 1


def ceiling(rows, model="game", baseline="linear"):
    """Sharp range of gains over all labels preserving actual quota in each chapter.

    Reverse pair contributions cancel. A product's change in sum of midranks against
    every peer is therefore its linear coefficient in the cross-group contrast.
    """
    comparisons = []
    flip = positive = negative = 0
    for subset in group(rows, lambda r: r["chapter"]).values():
        yes = [r for r in subset if r["chosen"]]
        no = [r for r in subset if not r["chosen"]]
        if not yes or not no:
            continue

        def delta(a, b):
            x, y = a["scores"], b["scores"]
            return twice(x[model], y[model]) - twice(x[baseline], y[baseline])

        gaps = [delta(a, b) for a in yes for b in no]
        positive += sum(x > 0 for x in gaps)
        negative += sum(x < 0 for x in gaps)
        flip += int(any(gaps))
        n = len(gaps)
        total = sum(gaps)
        coefficients = [(a, sum(delta(a, b) for b in subset)) for a in subset]
        if (
            sum(v for a, v in coefficients if a["chosen"]) != total
            or sum(v for _, v in coefficients) != 0
        ):
            raise ValueError("Ranking decomposition")
        record = {
            "pairs": n,
            "max_same_labels": sum(map(abs, gaps)) / (2 * n),
            "observed": total / (2 * n),
        }
        for by in ("chapter", "heading"):
            lo = hi = 0
            blocks = group(coefficients, lambda p, by=by: partitions(p[0], by))
            for cell in blocks.values():
                k = sum(r["chosen"] for r, _ in cell)
                v = sorted(d for _, d in cell)
                lo += sum(v[:k])
                hi += sum(v[len(v) - k :])
            if not lo <= total <= hi:
                raise ValueError("Infeasible extrema")
            record[by + "_min"] = lo / (2 * n)
            record[by + "_max"] = hi / (2 * n)
        comparisons.append(record)
    if not comparisons:
        raise ValueError("No comparisons")
    n = sum(r["pairs"] for r in comparisons)
    if (
        abs(
            ranks(rows, (model, baseline))[0]["macro"][model]
            - ranks(rows, (model, baseline))[0]["macro"][baseline]
            - fmean(r["observed"] for r in comparisons)
        )
        > 1.1e-7
    ):
        raise ValueError("Independent pair scores disagree")
    return {
        "chapters": len(comparisons),
        "with_change": flip,
        "flips_in_favour": positive,
        "flips_against": negative,
        "pairs": n,
        "largest": max(r["pairs"] for r in comparisons),
        "effective_chapters_pooled": rate(n * n, sum(r["pairs"] ** 2 for r in comparisons)),
        **{k: mean([r[k] for r in comparisons]) for k in comparisons[0] if k != "pairs"},
    }


def inclusion(counts, needed):
    """Probability that *all* specified positions enter a uniform fixed-quota sample."""
    return prod(comb(counts[k][0], m) / comb(counts[k][1], m) for k, m in needed.items())


def families(rows, strict):
    blocks = group(rows, lambda r: r["family"])
    out = Counter()
    expected = {}
    for by in ("chapter", "history"):

        def cell(r, by=by):
            return r["chapter"], partitions(r, by)

        universe = {k: (sum(r["chosen"] for r in b), len(b)) for k, b in group(rows, cell).items()}
        expected[by] = round(
            sum(
                len(b) * inclusion(universe, Counter(cell(r) for r in b))
                for b in blocks.values()
                if len(b) > 1
            ),
            7,
        )
    aggregates = []
    methods = ["bill", "seller", "outside", "control", "linear", "game"]
    if strict:
        methods += ["risk", "cover", "risk_only", "supply"]
    for b in blocks.values():
        k = sum(r["chosen"] for r in b)
        if k:
            out["selected_families"] += 1
            if len(b) == 1:
                out["singletons"] += 1
            elif len(b) == k:
                out["all_multi"] += 1
                out["positions_all_multi"] += k
            else:
                out["mixed"] += 1
                out["positions_mixed"] += k
        scores = {m: round(fmean(r["scores"][m] for r in b), 9) for m in methods}
        scores["value_sum"] = sum(r["usd"] for r in b)
        scores["number"] = len(b)
        aggregates.append(
            {"chapter": b[0]["chapter"], "chosen": k > 0, "mixed": 0 < k < len(b), "scores": scores}
        )
    rules = methods + ["number", "value_sum"]
    return {
        "support": dict(out),
        "expected_positions_all_multi": expected,
        "any": ranks(aggregates, rules)[0],
        "complete_only": ranks([r for r in aggregates if not r["mixed"]], rules)[0],
    }


def previous(rows):
    """Unsmoothed actual history where at least one loss could be measured."""
    eligible = []
    for r in rows:
        if not r["weighed"]:
            continue
        scores = {
            **r["scores"],
            "fraction": r["full"] / r["weighed"],
            "ever": int(r["full"] > 0),
            "per_opportunity": r["full"] / r["at_risk"],
            "losses": r["weighed"],
            "ever_lasted": int(r["kept"] > 0),
        }
        eligible.append({**r, "scores": scores})
    methods = ("bill", "control", "losses", "fraction", "ever", "per_opportunity", "ever_lasted")
    return {by: ranks(eligible, methods, by)[0] for by in ("chapter", "history")}


def vulnerable(rows):
    """Pre-policy stakes alone, at-risk stakes and at-risk stakes with outside coverage."""
    data = []
    for r in rows:
        s = {**r["scores"]}
        for key in ("bill", "seller", "tonnes", "vulnerable"):
            s[key + "_risk"] = s[key] * r["loss"]
            s[key + "_both"] = s[key + "_risk"] * r["coverage"]
        s["two"] = r["loss"] * r["coverage"]
        data.append({**r, "scores": s})
    keys = (
        "risk",
        "cover",
        "two",
        *(
            k + part
            for k in ("bill", "seller", "tonnes", "vulnerable")
            for part in ("", "_risk", "_both")
        ),
    )
    return ranks(data, keys)[0]


def challenge(records, maps):
    result = {}
    for case in ("both", "canada"):
        for strict in (False, True):
            rows = menu(join(records, maps, case), case, strict=strict)
            out = {
                "family": families(rows, strict),
                "history": previous(rows),
                "game_vs_linear": ceiling(rows),
            }
            if strict:
                out.update(stakes=vulnerable(rows), with_cover=ceiling(rows, "supply", "risk_only"))
            result[case + "_" + str(int(strict))] = out
    return result
