"""Score the locked product quantities and put an upper bound on same-product offsets."""

from collections import Counter
from statistics import mean

from trade_forecast_challenge import PERIODS
from trade_forecast_data import check, ym
from trade_forecast_forms import ALL, DIRECT, TEST
from trade_forecast_forms_data import GOODS
from trade_forecast_model import events
from trade_forecast_score import aggregate, loss, monthly, paired, reduced, rounded, won


def score_products(call, detail, t):
    check(call["target"] == ym(t) and set(call["q_kg"]) == set(ALL), "Wrong product call")
    outcomes = {name: detail[kind, group][0] for name, (kind, group, _) in GOODS.items()}
    scales = {name: max(1, v / 12_000) for name, v in call["scale_12m_kg"].items()}
    losses = {
        method: [
            loss([q / 1000 for q in forecast[name]], outcomes[name] / 1000, scales[name])
            for name in GOODS
        ]
        for method, forecast in call["q_kg"].items()
    }
    return {"target": ym(t), "china_kg": outcomes, "losses": losses}


def summarize_products(scores):
    months = monthly(scores, ALL)
    comparisons = {
        key: {
            "vs_direct": paired(months, key, ("direct",)),
            "vs_best": paired(months, key, DIRECT),
            "month_wins": won(months, key, DIRECT),
        }
        for key in ("allocate_pooled", "allocate_smooth", "fast")
    }
    transfer = comparisons["allocate_pooled"]["vs_direct"]
    return {
        "origins": len(scores),
        "metrics": {
            key: aggregate([cell for row in scores for cell in row["losses"][key]]) for key in ALL
        },
        "comparisons": comparisons,
        "transfer_pass": transfer["gain"] >= 0.05 and transfer["gain_lo"] > 0,
        "products": {
            name: {
                "zero_outcomes": sum(row["china_kg"][name] == 0 for row in scores),
                "metrics": {
                    key: reduced(aggregate([row["losses"][key][j] for row in scores]))
                    for key in ALL
                },
            }
            for j, name in enumerate(GOODS)
        },
    }


def match_kg(current, previous, exclude_rails=False):
    """Each grouping pools the same gross losses and gains within one month only."""
    loss, gain = Counter(), Counter()
    matched = 0
    for key in current.keys() | previous.keys():
        steel, group = key
        if exclude_rails and group == "41":
            continue
        china, rest = current.get(key, (0, 0))
        old_china, old_rest = previous.get(key, (0, 0))
        d, g = max(old_china - china, 0), max(rest - old_rest, 0)
        loss[steel] += d
        gain[steel] += g
        matched += min(d, g)
    by_type = sum(min(d, gain[steel]) for steel, d in loss.items())
    national = min(sum(loss.values()), sum(gain.values()))
    gross = sum(loss.values())
    check(0 <= matched <= by_type <= national <= gross, "Invalid offset bound")
    return {"gross": gross, "same_group_type": matched, "same_type": by_type, "national": national}


def summarize_matches(rows):
    check(rows and all(row["gross"] > 0 for row in rows), "Missing gross losses")
    gross = sum(r["gross"] for r in rows)
    return {
        "months": len(rows),
        "gross_kg": gross,
        **{
            unit: {
                "matched_kg": sum(r[unit] for r in rows),
                "fraction": sum(r[unit] for r in rows) / gross,
                "full_months": sum(r[unit] == r["gross"] for r in rows),
                "mean_month_fraction": mean(r[unit] / r["gross"] for r in rows),
            }
            for unit in ("same_group_type", "same_type", "national")
        },
    }


def exact_totals(row):
    return tuple(
        sum(values[i] for (kind, _), values in row.items() if kind == steel)
        for i in (0, 1)
        for steel in "ASC"
    )


def match_audit(panel, final):
    months = [t for period in PERIODS.values() for t in period]
    offset = {t: events(panel[t].tonnes, panel[t - 12].tonnes)[1] for t in months}
    chosen = [t for t in months if offset[t]]
    exact = {t: events(exact_totals(final[t]), exact_totals(final[t - 12]))[1] for t in months}
    return {
        "origins": len(months),
        "changed_events_at_kg_precision": sum(offset[t] != exact[t] for t in months),
        "all": summarize_matches([match_kg(final[t], final[t - 12]) for t in chosen]),
        "excluding_used_rails": summarize_matches(
            [match_kg(final[t], final[t - 12], True) for t in chosen]
        ),
        "months_by_period": {
            name: sum(offset[t] for t in period) for name, period in PERIODS.items()
        },
    }


def evaluate_products(panel, final, rows):
    check(len(rows) == len(TEST) > 0, "Product count")
    results = [score_products(row, final[t], t) for t, row in zip(TEST, rows, strict=True)]
    summary = summarize_products(results)
    summary["match"] = match_audit(panel, final)
    return results, rounded(summary)
