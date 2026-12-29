"""Constrain exporter changes by third buyers' simultaneous import changes."""

import json

from soy_annual import NAMES, trade
from soy_inputs import manifest, verify
from soy_routes import CN, OTHERS, US, delta, require, swaps, tonnes


def screen(shifts, threshold):
    markets = {}
    for buyer, gain in shifts[US].items():
        if buyer == CN or gain <= 0:
            continue
        opposite = sum(
            max(0, -s.get(buyer, 0))
            for seller, s in shifts.items()
            if seller != US and s.get(CN, 0) > 0
        )
        if (overlap := min(gain, opposite)) >= threshold:
            markets[buyer] = overlap
    return markets


def tighten(shifts, buyers, *, only=False):
    """Restrict both edges of a swap, preserving their respective signs."""
    result = {}
    for seller, d in shifts.items():
        limits = {}
        for j, x in d.items():
            if j not in buyers:
                limits[j] = 0 if only and j != CN else x
            else:
                y = buyers[j].get(seller, 0)
                limits[j] = min(x, max(0, y)) if x >= 0 else max(x, min(0, y))
        result[seller] = limits
    return result


def compute(folder):
    docs = manifest("buyers")
    verify(folder, docs)

    def series(i):
        return [trade(folder, i, y, imports=i not in NAMES)[0] for y in (2024, 2025)]

    shifts = {i: delta(*series(i)) for i in NAMES}
    targets = screen(shifts, 50000000)
    require({f"un-{j}-{y}.json" for j in targets for y in (2024, 2025)} == set(docs), "Buyer set")
    missing = rows = 0
    matched, measured, observed = {}, {}, {}
    for j in sorted(targets):
        estimated = set()
        two = []
        for y in (2024, 2025):
            blob = json.loads((folder / f"un-{j}-{y}.json").read_bytes())
            body = blob["data"]
            require(not blob["error"] and len(body) == blob["count"] < 500, "Incomplete response")
            if not body:
                missing += 1
                continue
            estimated.update(r["partnerCode"] for r in body if r["isNetWgtEstimated"])
            two.append({r["partnerCode"] for r in body})
        if len(two) < 2:
            continue
        a, b = series(j)
        rows += len(a) + len(b) + 2
        matched[j] = delta(a, b)
        # This split is per relevant leg. Other origins and even World can be estimated.
        if estimated.isdisjoint({US, *OTHERS}):
            measured[j] = matched[j]
            observed[j] = {k: v for k, v in matched[j].items() if k in two[0] & two[1]}
    china = delta(*series(CN))

    def audit(group):
        require(group, "No buyer coverage")
        return {
            "buyers": len(group),
            "local_overlap": tonnes(sum(targets[j] for j in group)),
            "seller_only": tonnes(
                swaps(
                    {
                        i: {j: x for j, x in s.items() if j in group or j == CN}
                        for i, s in shifts.items()
                    }
                )
            ),
            "same_buyers": tonnes(swaps(tighten(shifts, group, only=True))),
            "require_both_sides": tonnes(swaps(tighten(shifts, {CN: china, **group}, only=True))),
            "leave_others_open": tonnes(swaps(tighten(shifts, group))),
            "open_check_china": tonnes(swaps(tighten(shifts, {CN: china, **group}))),
        }

    return {
        "unit": "tonnes, 2025 vs 2024",
        "screened": len(targets),
        "local_overlap": tonnes(sum(targets.values())),
        "empty_queries": missing,
        "paired_rows": rows,
        "exporters": tonnes(swaps(shifts)),
        "check_china_alone": tonnes(swaps(tighten(shifts, {CN: china}))),
        "pairs": audit(matched),
        "no_relevant_estimates": audit(measured),
        "positive_at_both_dates": audit(observed),
    }
