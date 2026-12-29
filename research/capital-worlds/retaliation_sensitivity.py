"""Sensitivity of apparent coverage to measurement, prior scale and incomplete assignments."""

import json
from collections import Counter
from decimal import Decimal
from math import log
from statistics import fmean

from retaliation_data import CA, CN
from retaliation_inputs import LOCAL
from retaliation_observations import outcome
from retaliation_score import join, mean, menu, rate
from retaliation_shortfall import checks
from trade_signal_data import US


def nominal_weights(root, maps, rates, data, national):
    """Use 2024 US dollars on the listed sublines alone."""
    listed = set.union(*rates.values())
    raw = json.loads((root / LOCAL / "china-partial.json").read_bytes(), parse_float=Decimal)
    parts = Counter()
    for r in raw["data"]:
        if r["cmdCode"] in listed:
            parts[r["cmdCode"][:6]] += round(r["primaryValue"])
    values = {}
    for k, v in maps["both"].items():
        row = data.get((CN, 2024, k, US))
        if row and v["listed"]:
            values[k] = round(row["primaryValue"]) if v["all"] else parts[k]
    if sum(values.values()) != national["both"]["total"]:
        raise ValueError("Mismatched national exposure")
    return values


def exposure_totals(root, records, maps, rates, data, national):
    """Weight HS6 outcome indicators by listed dollars."""
    values = nominal_weights(root, maps, rates, data, national)
    rows = join(records, maps, "both")
    groups = {k: {r["hs"] for r in rows if r["kind"] == k} for k in ("made", "farm", "mine")}
    groups["main"] = {r["hs"] for r in menu(rows, "both")}
    groups["physical"] = {r["hs"] for r in menu(rows, "both", strict=True)}
    out = {}
    for label, keys in groups.items():
        report = {}
        # Keep quantity comparisons within each production class.
        for mode in ("main", "unestimated", "alt", "zero", "whole"):
            counts = Counter()
            amounts = Counter()
            for k in sorted(keys & values.keys()):
                if not values[k] or mode == "whole" and not maps["both"][k]["all"]:
                    continue
                s = outcome(data, CN, k, [2024], [2025], "main" if mode == "whole" else mode)
                flags = ["exposed"]
                if isinstance(s, str):
                    flags.append(s)
                else:
                    flags.append("known")
                    flags.extend(f for f in ("loss", "full", "short") if s[f])
                for f in flags:
                    counts[f] += 1
                    amounts[f] += values[k]
            report[mode] = {
                "positions": dict(counts),
                "dollar_shares": {
                    k: rate(amounts[k], amounts["exposed"])
                    for k in ("known", "loss", "full", "short")
                },
            }
        out[label] = report
    return out, checks(data, records, maps, values)


def balance(data, pairs, records, maps, case):
    """Residual gaps in pre-decision covariates and feasible ranges when an outcome is missing."""
    buyer = CN if case == "both" else CA
    index = {r["hs"]: r for r in join(records, maps, case)}
    sample = []
    complete = []
    ranges = {name: Counter() for name in ("loss", "full")}
    for pair in pairs:
        a, b = map(index.get, pair)
        values = {
            "same_family": a["family"] == b["family"],
            "same_use": a["use"] == b["use"],
            "same_prior": bool(a["prior"]) == bool(b["prior"]),
            "signed_log_usd": log(a["usd"] / b["usd"]),
            "absolute_log_usd": abs(log(a["usd"] / b["usd"])),
            "s_gap": a["s"] - b["s"],
            "absolute_s_gap": abs(a["s"] - b["s"]),
            "t_gap": a["t"] - b["t"],
            "industry_gap": a["i"] - b["i"],
        }
        sample.append(values)
        status = [outcome(data, buyer, k, [2024], [2025]) for k in pair]
        if all(isinstance(x, dict) for x in status):
            complete.append(values)
        if "small" in status:
            continue
        for name, c in ranges.items():
            c["denominator"] += 1
            for x, direction in zip(status, (1, -1), strict=True):
                if isinstance(x, str):
                    c["min"] += min(0, direction)
                    c["max"] += max(0, direction)
                else:
                    c["min"] += direction * int(x[name])
                    c["max"] += direction * int(x[name])

    def profile(sample):
        return (
            {"n": len(sample), **{k: mean([x[k] for x in sample]) for k in sample[0]}}
            if sample
            else {}
        )

    return {
        "assigned": profile(sample),
        "complete": profile(complete),
        "holding_known_sides_after_small_exclusions": {k: dict(c) for k, c in ranges.items()},
    }


def brier_stress(data, pairs, records, buyer, mode):
    index = {r["hs"]: r for r in records["2023"]["predictions"][str(buyer)]}
    obs = []
    for a, b in pairs:
        both = [outcome(data, buyer, k, [2024], [2025], mode) for k in (a, b)]
        if not all(isinstance(s, dict) for s in both):
            continue
        for i, (k, s) in enumerate(zip((a, b), both, strict=True)):
            if s["loss"]:
                obs.append((index[k], s["full"], a, i))

    def metric(sample):
        if not sample:
            return {"n": 0}
        vals = {
            f: round(fmean((r[f] - y) ** 2 for r, y, _, _ in sample), 7)
            for f in ("coverage", "local_full", "band_prior")
        }
        vals.update(
            n=len(sample),
            positive=sum(y for _, y, _, _ in sample),
            advantage=round(min(vals["local_full"], vals["band_prior"]) - vals["coverage"], 7),
        )
        return vals

    report = {
        "all": metric(obs),
        "target": metric([r for r in obs if not r[3]]),
        "control": metric([r for r in obs if r[3]]),
    }
    for name, width in (("omit_pair", 6), ("omit_chapter", 2)):
        groups = {p[:width] for _, _, p, _ in obs}
        if len(groups) > 1:
            changes = [metric([x for x in obs if x[2][:width] != k])["advantage"] for k in groups]
            report[name] = [len(groups), min(changes), max(changes)]
    return report


def assess(root, records, maps, rates, data, pairs, national):
    shadow = {}
    for case, label, buyer in (("both", "cn", CN), ("canada", "ca", CA)):
        shadow[label] = {
            "balance": balance(data, pairs[label], records, maps, case),
            "brier": {
                mode: brier_stress(data, pairs[label + "_signals"], records, buyer, mode)
                for mode in ("main", "alt", "any_size", "unestimated", "zero")
            },
        }
    shadow["nominal"], shadow["shortfall"] = exposure_totals(
        root, records, maps, rates, data, national
    )
    return shadow
