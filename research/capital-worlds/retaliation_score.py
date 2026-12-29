"""Fixed rankings, support and adverse menu comparisons for the 2025 decisions."""

import json
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from statistics import fmean, median

from retaliation_data import CA, CN, PRIVATE, SEAL
from retaliation_predict import CONTROL, GAME, PHYSICAL, SINGLE, logit, verify_lock

ROUNDS = {"feb": CN, "mar": CN, "both": CN, "canada": CA}
RULES = CONTROL + GAME
ADDED = ("trimmed",)
INDUSTRIAL = RULES + PHYSICAL + ADDED
MADE = "made"


def fixed():
    """For splitting a precommitted run locally. Full replay always reconstructs these."""
    records = json.loads((PRIVATE / "draft/dated.json").read_bytes())
    verify_lock(json.loads(SEAL.read_bytes()), records)
    return records


def rate(x, n):
    return round(x / n, 7) if n else None


def mean(values):
    return round(fmean(values), 7) if values else None


def group(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def join(records, maps, case, year="2023"):
    items = maps[case]
    buyer = ROUNDS[case]
    data = records[year]["predictions"][str(buyer)]
    result = []
    if any(r["hs"] not in items for r in data):
        raise ValueError("A retained HS6 has no national tariff item")
    for row in data:
        k = row["hs"]
        if case == "mar" and maps["feb"][k]["listed"]:
            continue
        flag = items[k]
        new = {**row, **flag, "chosen": bool(flag["listed"])}
        if "coverage" in row:
            extra = sum(logit(min(0.99, max(0.01, row[h]))) for h in ("loss", "coverage")) / 2
            new["scores"] = {**row["scores"], "trimmed": round(row["scores"]["control"] + extra, 9)}
        result.append(new)
    return result


def menu(rows, case, kind=MADE, *, broad=False, strict=False, whole=False):
    return [
        r
        for r in rows
        if "scores" in r
        and r["kind"] == kind
        and (kind != MADE or case == "canada" or broad or r["original"])
        and (not strict or "coverage" in r)
        and (not whole or not r["chosen"] or r["all"])
    ]


def support(items, rows, case):
    selected = [r for r in rows if r["chosen"]]
    main = menu(rows, case)

    def n(xs):
        sel = [r for r in xs if r["chosen"]]
        return [len(xs), len(sel), sum(r["listed"] for r in sel)]

    return {
        "national": sum(g["listed"] for g in items.values()),
        "hs6": sum(bool(g["listed"]) for g in items.values()),
        "wholly_selected": sum(g["all"] for g in items.values()),
        "stable": n(rows),
        "stable_all": sum(r["all"] for r in selected),
        "composition": dict(sorted(Counter(r["kind"] for r in selected).items())),
        "with_us_sales": n([r for r in rows if "usd" in r]),
        "original_including_inactive": n([r for r in rows if r["original"]]),
        "made_broad": n(menu(rows, case, broad=True)),
        "main": n(main),
        "whole": n(menu(rows, case, whole=True)),
        "physical": n(menu(rows, case, strict=True)),
        "farm": n(menu(rows, case, "farm")),
        "mine": n(menu(rows, case, "mine")),
        "physical_exclusions": {
            tag: n([r for r in main if rule(r)])
            for tag, rule in (
                ("no_us_mass", lambda r: r["us_kg"] is None),
                (
                    "small",
                    lambda r: (
                        r["us_kg"] is not None and (r["us_kg"] < 10_000 or r["usd"] < 100_000)
                    ),
                ),
                (
                    "outside_gap",
                    lambda r: (
                        r["usd"] >= 100_000 and (r["us_kg"] or 0) >= 10_000 and r["unknown"] > 0
                    ),
                ),
            )
        },
    }


def pair_wins(yes, no, key):
    """Count twice the wins, including one for each tie, without generating all pairs."""
    x = sorted(row["scores"][key] for row in no)
    return sum(bisect_left(x, r["scores"][key]) + bisect_right(x, r["scores"][key]) for r in yes)


def partitions(r, by):
    match by:
        case "chapter":
            return ()
        case "heading":
            return r["family"]
        case "industry":
            return r["naics"]
        case "band":
            return r["usd"].bit_length() - 1
        case "history":
            return (r["usd"].bit_length() - 1, r["prior"] > 0)
        case "end":
            return (r["use"], r["prior"] > 0)
        case "near":
            return (r["family"], r["usd"].bit_length() - 1)
        case _:
            raise ValueError("Unknown menu", by)


def ranks(rows, rules, by="chapter"):
    counts = Counter()
    hits = defaultdict(Counter)
    n = positions = 0
    for (ch, _), cell in group(rows, lambda r: (r["chapter"], partitions(r, by))).items():
        yes = [r for r in cell if r["chosen"]]
        no = [r for r in cell if not r["chosen"]]
        if not yes or not no:
            continue
        n += 1
        positions += len(yes)
        counts[ch] += len(yes) * len(no)
        for key in rules:
            hits[ch][key] += pair_wins(yes, no, key)
    macro = {}
    pooled = {}
    for key in rules:
        macro[key] = mean([hits[ch][key] / (2 * m) for ch, m in counts.items()])
        pooled[key] = rate(sum(v[key] for v in hits.values()), 2 * sum(counts.values()))
    info = {
        "eligible": len(rows),
        "selected": sum(r["chosen"] for r in rows),
        "chapters": len(counts),
        "cells": n,
        "informative": positions,
        "pairs": sum(counts.values()),
        "macro": macro,
        "pooled": pooled,
    }
    detail = {k: [hits[ch][k] / (2 * counts[ch]) for ch in sorted(counts)] for k in rules}
    return info, detail


def primary(rows, strict):
    import numpy as np

    rules = INDUSTRIAL if strict else RULES
    name = "supply" if strict else "game"
    comparison = CONTROL + (("tonnes", *SINGLE, "local_cover", "easier") if strict else ())
    info, detail = ranks(rows, rules)
    size = info["chapters"]
    if size < 2:
        return {**info, "passed": False, "gain": None}
    a = np.array([detail[k] for k in comparison])
    x = np.array(detail[name])
    champion = int(a.mean(axis=1).argmax())
    gain = float(x.mean() - a[champion].mean())
    loo = (x.sum() - x - (a.sum(axis=1)[:, None] - a).max(axis=0)) / (size - 1)
    weights = np.random.default_rng(425).multinomial(size, [1 / size] * size, size=5000) / size
    deltas = weights @ x - (weights @ a.T).max(axis=1)
    return {
        **info,
        "best": comparison[champion],
        "gain": round(gain, 7),
        "drop": [round(float(loo.min()), 7), round(float(loo.max()), 7)],
        "resample": [round(float(v), 7) for v in np.quantile(deltas, [0.025, 0.975])],
        "passed": bool(gain >= 0.02 and loo.min() > 0 and size >= 10 and info["informative"] >= 50),
    }


def top(rows, key):
    k = sum(r["chosen"] for r in rows)
    if not k:
        return 0.0
    cut = sorted(r["scores"][key] for r in rows)[-k]
    higher = [r for r in rows if r["scores"][key] > cut]
    tied = [r for r in rows if r["scores"][key] == cut]
    return sum(r["chosen"] for r in higher) + (k - len(higher)) * sum(
        r["chosen"] for r in tied
    ) / len(tied)


def capture(rows, strict):
    rules = INDUSTRIAL if strict else RULES
    cells = group(rows, lambda r: r["chapter"])
    return {
        k: [round(top(rows, k), 5), round(sum(top(s, k) for s in cells.values()), 5)] for k in rules
    }


def summary(rows):
    def stats(sample):
        d = {
            k: mean([r[k] for r in sample])
            for k in ("v", "s", "t", "n", "p", "net", "food_consumer")
        }
        measured = [r for r in sample if "coverage" in r]
        d.update({k: mean([r[k] for r in measured]) for k in ("coverage", "loss", "band_prior")})
        if sample:
            d.update(
                n_products=len(sample),
                usd=sum(r["usd"] for r in sample),
                median_usd=median(r["usd"] for r in sample),
                repeated=sum(r["prior"] > 0 for r in sample),
                complete=len(measured),
            )
        return d

    totals = {}
    for flag, name in ((True, "chosen"), (False, "others")):
        sample = [r for r in rows if r["chosen"] == flag]
        out = stats(sample)
        totals[name] = out
        out["history"] = {
            k: sum(r[k] for r in sample)
            for k in ("at_risk", "falls", "weighed", "full", "later", "kept")
        }
        out["products"] = {
            k: sum(r[k] > 0 for r in sample)
            for k in ("at_risk", "falls", "weighed", "full", "kept")
        }
        out["weighted"] = {
            k: rate(sum(r[k] * r["usd"] for r in sample), sum(r["usd"] for r in sample))
            for k in ("s", "t", "v")
        }
    return totals


def reverse(left, right):
    """Hold the actual government's policy history and control index fixed."""
    other = {r["hs"]: r for r in right}
    rows = []
    for r in left:
        if r["hs"] not in other:
            continue
        twin = other[r["hs"]]
        ours = r["scores"]
        theirs = twin["scores"]
        x = {**ours}
        for k in ("game", "supply", "risk_only", "cover_only"):
            if k in ours and k in theirs:
                x["wrong_" + k] = round(ours["control"] + theirs[k] - theirs["control"], 9)
        x["wrong_s"] = theirs["outside"]
        rows.append({**r, "scores": x})
    a = ("control", "outside", "wrong_s", "game", "wrong_game")
    b = ("risk_only", "wrong_risk_only", "cover_only", "wrong_cover_only", "supply", "wrong_supply")
    return {
        "sales": ranks(rows, a)[0],
        "physical": ranks([r for r in rows if "wrong_supply" in r["scores"]], a + b)[0],
    }


def stress(rows, strict):
    keys = ("bill", "exposure", "control", "static", "linear", "game")
    if strict:
        keys += ("cover", "risk_only", "cover_only", "supply", "reverse", "trimmed")
    result = {}
    for by in ("heading", "industry", "band", "end", "history", "near"):
        stats, _ = ranks(rows, keys, by)
        del stats["pooled"]
        result[by] = stats
    result["whole"] = ranks([r for r in rows if not r["chosen"] or r["all"]], keys)[0]
    return result


def score(records, maps):
    output = {}
    for year in ("2023", "2022"):
        table = {}
        for case in ROUNDS:
            rows = join(records, maps, case, year)
            main = menu(rows, case)
            physical = menu(rows, case, strict=True)
            result = {
                "support": support(maps[case], rows, case),
                "sales": primary(main, False),
                "physical": primary(physical, True),
            }
            if year == "2023":
                result["profiles"] = summary(main)
                result["broad"] = ranks(menu(rows, case, broad=True), RULES)[0]
                if case in ("both", "canada"):
                    for strict, x in ((False, main), (True, physical)):
                        group_name = "physical" if strict else "sales"
                        result[group_name]["top"] = capture(x, strict)
                        result[group_name]["stress"] = stress(x, strict)
                    alt = "canada" if case == "both" else "both"
                    result["opposite"] = reverse(main, menu(join(records, maps, alt), alt))
                for kind in ("farm", "mine"):
                    raw = menu(rows, case, kind)
                    if any(r["chosen"] for r in raw):
                        result[kind] = {"ranks": ranks(raw, RULES)[0], "profiles": summary(raw)}
            table[case] = result
        output[year] = table
    return output
