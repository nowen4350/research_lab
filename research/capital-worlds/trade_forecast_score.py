"""Joint scoring of already sealed forecasts. Lower loss and smaller widths are better."""

import math
import random
from collections import Counter
from statistics import mean

from trade_forecast_challenge import EVENT_ALTERNATIVES, NEW, validate_new
from trade_forecast_data import CLASSES, check, ym
from trade_forecast_lock import validate
from trade_forecast_model import METHODS, SIMPLE, events


def loss(quantiles, y, scale):
    """WIS on the published five quantiles, plus calibration and sharpness components."""
    check(len(quantiles) == 5 and sorted(quantiles) == quantiles, "Invalid intervals")
    check(y >= 0 and scale > 0, "Invalid resolution")
    error = quantiles[2] - y
    parts = 0.5 * abs(error)
    out = {"ae_t": abs(error), "scaled_ae": abs(error) / scale, "bias_t": error}
    for pct, i, alpha in [(50, 1, 0.5), (80, 0, 0.2)]:
        lo, hi = quantiles[i], quantiles[4 - i]
        width = hi - lo
        parts += alpha / 2 * width + max(0, lo - y, y - hi)
        out[f"width{pct}_t"] = width
        out[f"scaled_width{pct}"] = width / scale
        out[f"inside{pct}"] = int(lo <= y <= hi)
        out[f"below{pct}"] = int(y < lo)
        out[f"above{pct}"] = int(y > hi)
    out["wis_t"] = parts / 2.5
    out["scaled_wis"] = out["wis_t"] / scale
    return out


def score_one(issued, observed, methods=METHODS):
    validate(issued, observed.t, methods)
    check(observed.release.isoformat() > issued["cutoff_et"], "Target already observed")
    forecast = issued["q10_25_50_75_90"]
    scales = [v / 12 for v in issued["scale_12m_sum"]]
    losses = {
        method: [
            loss(forecast[method][product], observed.tonnes[j], scales[j])
            for j, product in enumerate(CLASSES)
        ]
        for method in methods
    }
    outcomes = events(observed.tonnes, issued["prior_year_tonnes"])
    event_losses = {}
    for name, counts in issued["down_offset_counts"].items():
        probabilities = [n / issued["calibration_n"] for n in counts]
        event_losses[name] = [(p - y) ** 2 for p, y in zip(probabilities, outcomes, strict=True)]
    return {
        "target": ym(observed.t),
        "outcomes": list(outcomes),
        "brier": event_losses,
        "losses": losses,
    }


def aggregate(cells):
    check(cells, "No comparisons")
    stats = {"n": len(cells)}
    for key in cells[0]:
        entries = [cell[key] for cell in cells]
        stats[key] = sum(entries) if key.startswith(("inside", "below", "above")) else mean(entries)
    for pct in (50, 80):
        check(
            sum(stats[f"{part}{pct}"] for part in ("inside", "below", "above")) == len(cells),
            "Coverage accounting",
        )
    return stats


def monthly(scores, methods):
    return {
        name: [mean(c["scaled_wis"] for c in entry["losses"][name]) for entry in scores]
        for name in methods
    }


def paired(months, candidate="pooled", opponents=SIMPLE, length=12, draws=5000, relative=True):
    """Resample intact origins. The best simple method can change on every draw."""
    n = len(months[candidate])
    check(n > 0 and length > 0 and draws > 0 and draws % 40 == 0, "Invalid block sample")
    check(all(len(months[key]) == n for key in opponents), "Unpaired methods")

    def gain(sample):
        other = min(math.fsum(months[key][i] for i in sample) for key in opponents)
        own = math.fsum(months[candidate][i] for i in sample)
        return 1 - own / other if relative else (other - own) / len(sample)

    rng = random.Random(301)
    samples = []
    for _ in range(draws):
        indices = []
        while len(indices) < n:
            start = rng.randrange(n)
            indices.extend((start + i) % n for i in range(length))
        samples.append(gain(indices[:n]))
    samples.sort()
    return {
        "candidate": candidate,
        "best_baseline": min(opponents, key=lambda key: mean(months[key])),
        "gain": gain(range(n)),
        "gain_lo": samples[draws // 40 - 1],
        "gain_hi": samples[draws * 39 // 40 - 1],
        "block_months": length,
        "draws": draws,
    }


def won(months, candidate, opponents):
    return {
        other: sum(a < b for a, b in zip(months[candidate], months[other], strict=True))
        for other in opponents
    }


def gate(metrics, comparison):
    pooled, official = metrics["pooled"], metrics["median6"]
    return {
        "gain_at_least_5pct": comparison["gain"] >= 0.05,
        "positive_lower_endpoint": comparison["gain_lo"] > 0,
        "scaled_ae_not_worse": pooled["scaled_ae"] <= official["scaled_ae"],
        "coverage80_in_range": 0.72 <= pooled["inside80"] / pooled["n"] <= 0.88,
        "width80_in_range": pooled["scaled_width80"] <= 1.1 * official["scaled_width80"],
    }


def event_summary(scores):
    return {
        event: {
            "n": len(scores),
            "occurred": sum(s["outcomes"][j] for s in scores),
            **{
                f"brier_{key}": mean(s["brier"][key][j] for s in scores)
                for key in scores[0]["brier"]
            },
        }
        for j, event in enumerate(("china_down", "offset"))
    }


def reduced(metrics):
    fields = ("n", "ae_t", "scaled_wis", "inside50", "inside80", "width80_t")
    return {key: metrics[key] for key in fields}


def summarize(scores, methods=METHODS):
    check(scores, "No forecast origins")
    months = monthly(scores, methods)
    metrics = {
        key: aggregate([cell for s in scores for cell in s["losses"][key]]) for key in methods
    }
    comparison = paired(months)
    worst_error, worst_month, worst_class = max(
        (item["ae_t"], score["target"], CLASSES[j])
        for score in scores
        for j, item in enumerate(score["losses"]["median6"])
    )
    return {
        "origins": len(scores),
        "metrics": metrics,
        "paired": comparison,
        "gate": gate(metrics, comparison),
        "month_wins": {key: won(months, key, SIMPLE) for key in ("pooled", "median6")},
        "events": event_summary(scores),
        "by_class": {
            label: {
                method: reduced(aggregate([s["losses"][method][j] for s in scores]))
                for method in ("median6", "pooled", comparison["best_baseline"])
            }
            for j, label in enumerate(CLASSES)
        },
        "years": {
            year: {
                method: reduced(
                    aggregate(
                        [
                            cell
                            for s in scores
                            if s["target"][:4] == year
                            for cell in s["losses"][method]
                        ]
                    )
                )
                for method in ("median6", "pooled", comparison["best_baseline"])
            }
            for year in sorted({s["target"][:4] for s in scores})
        },
        "maximum_official_absolute_error": {
            "tonnes": worst_error,
            "class": worst_class,
            "month": worst_month,
        },
    }


def rounded(obj):
    if isinstance(obj, float):
        return round(obj, 8)
    if isinstance(obj, dict):
        return {key: rounded(value) for key, value in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(value) for value in obj]
    return obj


def evaluate(panel, forecasts, targets, methods=METHODS):
    check(len(forecasts) == len(targets) > 0, "Wrong number of predictions")
    scores = [score_one(row, panel[t], methods) for row, t in zip(forecasts, targets, strict=True)]
    check(len(Counter(s["target"] for s in scores)) == len(targets), "Duplicate origins")
    return scores, rounded(summarize(scores, methods))


def within_class_offset(current, previous):
    """Can all lost tons be matched to other-origin gains in the same steel class?"""
    return all(
        c >= p or c + r >= p + s
        for c, p, r, s in zip(current[:3], previous[:3], current[3:], previous[3:], strict=True)
    )


def score_new(base, extra, observed):
    validate_new(base, extra)
    merged = {
        **base,
        "q10_25_50_75_90": {**base["q10_25_50_75_90"], **extra["quantiles"]},
    }
    score = score_one(merged, observed, (*METHODS, *NEW))
    for name in EVENT_ALTERNATIVES:
        down, offset, n = extra["events_down_offset_n"][name]
        score["brier"][name] = [
            (p / n - y) ** 2 for p, y in zip((down, offset), score["outcomes"], strict=True)
        ]
    score["used"] = bool(extra["preliminary_usable"])
    score["same_class"] = int(
        bool(score["outcomes"][1])
        and within_class_offset(observed.tonnes, base["prior_year_tonnes"])
    )
    score["losses"]["joint"] = []
    for j, product in enumerate(CLASSES):
        lo, hi = extra["joint80"][product]
        y = observed.tonnes[j]
        score["losses"]["joint"].append(
            {
                "width80_t": hi - lo,
                "scaled_width80": 12 * (hi - lo) / base["scale_12m_sum"][j],
                "inside80": int(lo <= y <= hi),
            }
        )
    return score


def simultaneous(scores):
    results = {}
    for name in ("median6", "smooth", "early", "ranked", "joint"):
        rows = [s["losses"][name] for s in scores]
        results[name] = {
            "origins": len(rows),
            "all_three_inside": sum(all(c["inside80"] for c in row) for row in rows),
            "width80_t": mean(c["width80_t"] for row in rows for c in row),
            "scaled_width80": mean(c["scaled_width80"] for row in rows for c in row),
        }
    return results


def additional_results(scores):
    check(scores, "No supplemental forecasts")
    metrics = {key: aggregate([cell for s in scores for cell in s["losses"][key]]) for key in NEW}
    months = monthly(scores, (*SIMPLE, *NEW))
    fast = paired(months, "early", ("smooth",))
    comparisons = {}
    for used in (False, True):
        group = [s for s in scores if s["used"] == used]
        check(group, "Expected both timely and fallback origins")
        comparisons["timely" if used else "fallback"] = {
            method: reduced(aggregate([cell for s in group for cell in s["losses"][method]]))
            for method in ("smooth", "early")
        }

    opponents = ("frequency", *EVENT_ALTERNATIVES)
    event_losses = {k: [score["brier"][k][1] for score in scores] for k in ("paired", *opponents)}
    return rounded(
        {
            "metrics": metrics,
            "by_availability": comparisons,
            "early_vs_smooth": fast,
            "passes": fast["gain"] >= 0.05 and fast["gain_lo"] > 0,
            "early_vs_best": paired(months, "early"),
            "events": event_summary(scores),
            "offset_brier_difference": paired(event_losses, "paired", opponents, relative=False),
            "same_class_offset_n": sum(s["same_class"] for s in scores),
            "joint_coverage": simultaneous(scores),
        }
    )
