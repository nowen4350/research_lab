"""How many nominal choices can move the observed losses? No reassignment of tariffs."""

import json
from fractions import Fraction as F

from retaliation_data import CN, HERE
from retaliation_mobility_plan import validate
from retaliation_observations import outcome, parse, propose, queries, totals
from retaliation_score import join, menu, rate
from retaliation_sensitivity import nominal_weights
from trade_signal_data import US

DIR = "retaliation-transfer/v1/mobility"
LEDGER = HERE / "retaliation-mobile-inputs.json"
METRICS = ("loss", "joint", "fall", "fill")


def agree(data, observed, expected, years):
    columns = ("primaryValue", "netWgt", "isNetWgtEstimated", "isReported", "isAggregate")
    count = missing = 0
    for k in expected:
        for year in years:
            for partner in (US, 0):
                key = CN, year, k, partner
                r, s = data.get(key), observed.get(key)
                if (r is None) != (s is None) or (r and any(r[v] != s[v] for v in columns)):
                    raise ValueError("Original and repeated extracts disagree")
                count += int(r is not None)
                missing += int(r is None)
    if not count:
        raise ValueError("No comparison")
    return {"repeated": count, "repeated_absence": missing, "observations": len(data)}


def read(root, query, observed, prior):
    folder = root / DIR
    if propose(folder, query) != json.loads(LEDGER.read_bytes()):
        raise ValueError("Basket data changed")
    data = {}
    for name, _, reporter, year, codes in queries(query):
        for r in parse(folder / name, reporter, year, codes):
            key = reporter, year, r["cmdCode"], r["partnerCode"]
            if key in data:
                raise ValueError("Duplicate observations")
            data[key] = r
    periods, allcodes = query["156-A"]
    return data, agree(data, observed, set(allcodes) & set(prior), periods)


def measured(raw, k, y, mode):
    state = outcome(raw, CN, k, [y], [y + 1], mode)
    if isinstance(state, str):
        return None
    if not state["loss"]:
        return (0, 0, F(0), F(0))
    _, u, a = totals(raw, CN, k, [y], mode)
    _, t, b = totals(raw, CN, k, [y + 1], mode)
    d = F(u - t) / F(u)
    g = min(d, max(F(0), F(b - a) / F(u)))
    if not F(3, 10) <= d <= 1 or state["full"] != (d == g):
        raise ValueError("Incorrect event")
    return 1, int(state["full"]), d, g


def limits(bill, scores, removed, added):
    """Unmeasured exposure can add zero to the full prior bill on each side."""
    if removed & added or not removed or not added:
        raise ValueError("Only changed positions")
    delta = [F(0)] * 4
    low = high = 0
    for sign, changes in [(-1, removed), (1, added)]:
        for k in changes:
            w = sign * bill[k]
            value = scores[k]
            if value is None:
                low += min(w, 0)
                high += max(w, 0)
            else:
                for i, v in enumerate(value):
                    delta[i] += w * v
    return [(v + low, v + high) for v in delta]


def directions(bill, scores, swaps):
    summary = {k: [0, 0, 0] for k in METRICS}
    for remove, add in swaps:
        bounds = limits(bill, scores, remove, add)
        for (lo, hi), name in zip(bounds, METRICS, strict=True):
            # The actual bill is the same positive denominator on both sides.
            summary[name][0 if lo > 0 else (1 if hi < 0 else 2)] += 1
    return summary


def support(bill, actual, choices, events, previous, listed, total):
    """Unchanged goods cancel even if their flows are missing."""
    if not choices:
        return {"alternatives": 0}
    actual = set(actual)
    swaps = [(actual - set(a), set(a) - actual) for a in choices]
    if any(len(a) != len(b) or not a for a, b in swaps):
        raise ValueError("Inconsistent alternative")
    common = actual.intersection(*choices)
    changing = actual - common
    if changing != set.union(*(a for a, b in swaps)):
        raise ValueError("Overlapping menu")

    def usd(keys):
        return sum(bill[k] for k in keys)

    def loss(values, keys):
        return sum(
            (
                values.get(k, 0) * events["main"][2024][k][2]
                for k in keys
                if events["main"][2024][k]
            ),
            F(0),
        )

    out = {
        "alternatives": len(swaps),
        "movable": len(changing),
        "new": len(set.union(*(b for a, b in swaps))),
        "ever_share": rate(usd(changing), usd(actual)),
        "one_share": rate(max(usd(drop) for drop, add in swaps), usd(actual)),
        "observed_loss_share": rate(float(loss(bill, changing)), float(loss(bill, actual))),
        "all_manufacturing_loss_share": rate(float(loss(listed, changing)), float(total)),
    }
    for mode, series in events.items():
        known = {k for k in bill if all(series[y].get(k) is not None for y in (2023, 2024))}
        out[mode] = {
            "comparable": sum(a | b <= known for a, b in swaps),
            "unseen_comparable": sum(a | b <= known and bool(b - previous) for a, b in swaps),
            "earlier": directions(bill, series[2023], swaps),
            "later": directions(bill, series[2024], swaps),
        }
    return out


def report(root, menus, scenarios, requests, observed, records, maps, rates, impact):
    query, baskets = validate(menus, scenarios, requests)
    prior = set(requests["156-A"][1])
    data, cross = read(root, query, observed, prior)
    weights = nominal_weights(root, maps, rates, observed, impact["national"])
    main = [r["hs"] for r in menu(join(records, maps, "both"), "both") if r["chosen"]]
    total = sum(
        (weights.get(k, 0) * dec[2] for k in main if (dec := measured(observed, k, 2024, "main"))),
        F(0),
    )
    if (
        rate(float(total), sum(weights.get(k, 0) for k in main))
        != impact["sensitivity"]["shortfall"]["main"]["fall_index"]
    ):
        raise ValueError("Wrong underlying shortfall")
    events = {
        m: {y: {k: measured(data, k, y, m) for k in query["156-A"][1]} for y in (2023, 2024)}
        for m in ("main", "unestimated")
    }
    results = {}
    for title, (inputs, actual, options) in baskets.items():
        bill = {k: v[0] for k, v in inputs.items()}
        results[title] = {
            "positions": len(actual),
            "menus": {
                n: support(bill, actual, choices, events, prior, weights, total)
                for n, choices in options.items()
            },
        }
    return {"audit": cross, "results": results}
