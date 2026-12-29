"""Exploratory probability and exchange tests after discovering a rank ceiling."""

from collections import Counter
from statistics import fmean

from retaliation_predict import continuation
from retaliation_score import group, join, mean, menu, partitions


def log_cost(scores, chosen):
    """Negative log probability of this subset conditional on size, fixed score units."""
    import numpy as np

    if not scores or len(scores) != len(chosen) or not np.isfinite(scores).all():
        raise ValueError("Invalid cost calculation")
    k = sum(chosen)
    if k in (0, len(chosen)):
        return 0.0
    # Complementing the choice also negates scores. Keep the DP short.
    if k > len(scores) / 2:
        return log_cost([-s for s in scores], [not v for v in chosen])
    dp = np.full(k + 1, -np.inf)
    dp[0] = 0.0
    center = fmean(scores)
    for s in scores:
        dp[1:] = np.logaddexp(dp[1:], dp[:-1] + (s - center))
    cost = float(dp[k] - sum(x - center for x, b in zip(scores, chosen, strict=True) if b))
    if cost < -1e-9:
        raise ValueError("Probability greater than one")
    return max(0.0, cost)


def allocation(rows, by, methods, scale):
    raw = Counter()
    count = n = 0
    for cell in group(rows, lambda r: (r["chapter"], partitions(r, by))).values():
        chosen = [x["chosen"] for x in cell]
        if all(chosen) or not any(chosen):
            continue
        n += len(chosen)
        count += 1
        for key in methods:
            raw[key] += log_cost([x["scores"][key] * scale for x in cell], chosen)
    if count == 0:
        raise ValueError("Empty comparison")
    return {"cells": count, "positions": n, "nats": {k: round(v / n, 8) for k, v in raw.items()}}


def difference(a, b, V, N, k):
    """Package payoff of the observed basket minus replacing a by b."""
    dv = a["v"] - b["v"]
    dn = a["net"] - b["net"]
    direct = a["scores"]["control"] - b["scores"]["control"]
    cross = -0.16 * (V * dn + N * dv - dn * dv) / k
    value = direct + dn + dv + cross
    confirm = direct + k * (continuation(V / k, N / k) - continuation((V - dv) / k, (N - dn) / k))
    if abs(value - confirm) > 1e-9:
        raise ValueError("Inconsistent strategic exchange")
    return round(value, 8)


def swaps(rows):
    """Condition on all other actual positions. Only the counterfactual changes the package."""
    actual = [x for x in rows if x["chosen"]]
    V, N, B = [sum(r[j] for r in actual) for j in ("v", "net", "usd")]
    chapters = []
    for subset in group(rows, lambda r: r["chapter"]).values():
        yes = [r for r in subset if r["chosen"]]
        no = [r for r in subset if not r["chosen"]]
        if not yes or not no:
            continue
        tally = Counter()
        for a in yes:
            for b in no:
                if 20 * abs(a["usd"] - b["usd"]) > B:
                    continue
                tally["pairs"] += 1
                games = {
                    j: round(a["scores"][j] - b["scores"][j], 8)
                    for j in ("control", "static", "linear", "game")
                }
                games["shared"] = difference(a, b, V, N, len(actual))
                for key, x in games.items():
                    tally[key] += int(x > 0) - int(x < 0) + 1
                tally["disagree"] += int((games["shared"] > 0) != (games["linear"] > 0))
        if tally["pairs"]:
            chapters.append(tally)
    return {
        "chapters": len(chapters),
        "pairs": sum(t["pairs"] for t in chapters),
        "disagree": sum(t["disagree"] for t in chapters),
        "macro": {
            k: mean([t[k] / (2 * t["pairs"]) for t in chapters])
            for k in ("control", "static", "linear", "game", "shared")
        },
    }


def contest(records, maps):
    out = {}
    for case in ("both", "canada"):
        main = join(records, maps, case)
        for strict in (False, True):
            rows = menu(main, case, strict=strict)
            methods = (
                "constant",
                "control",
                "static",
                "linear",
                "game",
                "no_reward",
                "cheap",
                "expensive",
            )
            if strict:
                methods += ("risk_only", "cover_only", "band_only", "supply", "reverse")
            result = {"exchange": swaps(rows)}
            for by in ("chapter", "heading", "history"):
                result[by] = {str(t): allocation(rows, by, methods, t) for t in (0.5, 1, 2)}
            out[case + "_" + str(int(strict))] = result
    return out
