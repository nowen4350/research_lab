"""Same-reference-year revision diagnostics, with no lookup of 2025 tariff tags."""

import json
from collections import Counter
from statistics import fmean

from retaliation_data import BUYERS, CN, HERE, TRADE, panel
from retaliation_inputs import LOCAL, TARIFF, classify, history, stable, verify
from retaliation_predict import predict_market, prior_rates, training
from trade_signal_prior import summarize


def changes(earlier, later, buyer):
    from scipy.stats import spearmanr

    def eligible(rows):
        return {
            r["hs"]: r
            for r in rows
            if r["kind"] == "made" and "scores" in r and (buyer != CN or r["original"])
        }

    x, y = eligible(earlier), eligible(later)
    common = sorted(x.keys() & y.keys())

    def same_signal(a):
        return {k for k, v in a.items() if "coverage" in v}

    metrics = {}
    for name in ("bill", "exposure", "control", "game", "risk", "cover", "supply"):
        pairs = [
            (x[k]["scores"][name], y[k]["scores"][name])
            for k in common
            if name in x[k]["scores"] and name in y[k]["scores"]
        ]
        if len(pairs) < 50:
            raise ValueError("No comparable scores")
        a, b = zip(*pairs, strict=True)
        row = {
            "n": len(pairs),
            "different": sum(s != t for s, t in pairs),
            "rho": round(float(spearmanr(a, b).statistic), 7),
        }
        if name in ("risk", "cover"):
            row["mean_abs"] = round(fmean(abs(s - t) for s, t in pairs), 7)
        metrics[name] = row
    return {
        "earlier": len(x),
        "later": len(y),
        "common": len(common),
        "new_signal": len(same_signal(y) - same_signal(x)),
        "lost_signal": len(same_signal(x) - same_signal(y)),
        "scores": metrics,
    }


def counts(rows):
    c = Counter()
    for year in ("2019", "2020", "2021"):
        for block in rows[year].values():
            c.update(block)
    stats = summarize(c)
    return {k: {i: r[i] for i in ("yes", "observed", "bounds")} for k, r in stats.items()}


def audit(root, records):
    """Recompute 2022 in the second vintage. Update only 2023 routes in the third."""
    verify(root, "revision")
    verify(root, "predictor")
    ref, us = panel(root / LOCAL / TRADE)
    latest, rev_us = panel(root / TARIFF / "baci.zip")
    menu = classify(root, ref[CN][2017])
    revised = classify(root, latest[CN][2017])
    old = {r["hs"] for r in records["2022"]["predictions"][str(CN)] if r["original"]}
    keep = stable(root / LOCAL)
    if old != (menu[0] & keep) or menu[0] != revised[0]:
        raise ValueError("Changed manufacturing roster")
    pre = (keep, *menu)
    fits, info = training(ref[CN], menu[0])
    if info["counts"] != records["2023"]["training"]:
        raise ValueError("Training revisions not isolated")
    rates = prior_rates(info["counts"])
    past = history(root)
    out = {}
    for year in (2022, 2023):
        result = out[str(year)] = {}
        for b in BUYERS:
            slices = {y: values for y, values in ref[b].items() if y <= year}
            if year == 2023:
                slices[year] = latest[b][year]
            new = predict_market(
                b, slices, us if year == 2022 else rev_us, pre, past[b], fits, rates, year
            )
            result[str(b)] = changes(records[str(year)]["predictions"][str(b)], new, b)
    out["training"] = {
        "202401b": counts(records["2022"]["training"]),
        "202501": counts(records["2023"]["training"]),
        "202601": counts(json.loads((HERE / "trade_signal_prior.json").read_bytes())),
    }
    return out
