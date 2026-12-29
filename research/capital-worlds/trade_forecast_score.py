"""Joint scoring of already sealed forecasts. Lower loss and smaller widths are better."""

import math
import random
from collections import Counter
from statistics import mean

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


def paired(months, candidate="pooled", opponents=SIMPLE, length=12, draws=5000):
    """Resample intact origins. The best simple method can change on every draw."""
    n = len(months[candidate])
    check(n > 0 and length > 0 and draws > 0 and draws % 40 == 0, "Invalid block sample")
    check(all(len(months[key]) == n for key in opponents), "Unpaired methods")

    def gain(sample):
        other = min(math.fsum(months[key][i] for i in sample) for key in opponents)
        return 1 - math.fsum(months[candidate][i] for i in sample) / other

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
