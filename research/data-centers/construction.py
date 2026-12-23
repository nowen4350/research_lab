"""Infer operating facility power from national starts and unfinished construction."""

from argparse import ArgumentParser
from itertools import combinations
from math import fsum, isfinite, log, log1p, sqrt
from pathlib import Path
from statistics import NormalDist

from build_pace import annual_twh
from completion_rate import scenarios
from construction_inputs import construction_inputs
from ledger import read, report
from supply import rounded

# Indices are months from January 2020. Stocks are measured at exclusive cutoffs.
OCT25, OCT26, JAN27, JAN28 = 70, 82, 84, 96
DELAYS = range(6, 49)


def stock(starts, cut, delay):
    """At fixed delay d, precisely the last d cohorts remain under construction."""
    if not 0 < delay <= cut <= len(starts):
        raise ValueError("Stock needs the complete lookback")
    return sum(starts[cut - delay : cut])


def duration(centre, cv, delays):
    """Round lognormal months to nearest integer and pool both tails at the endpoints."""
    if not isfinite(cv) or cv <= 0 or delays.step != 1 or delays.start < 1 or not delays:
        raise ValueError("Invalid duration model")
    normal = NormalDist(centre, sqrt(log1p(cv * cv)))
    previous = 0
    weights = {}
    for d in delays:
        cumulative = normal.cdf(log(d + 0.5)) if d < delays[-1] else 1
        weights[d] = cumulative - previous
        previous = cumulative
    return weights


def mix(weights, value):
    return fsum(w * value(d) for d, w in weights.items())


def fit(starts, target, cv, delays=DELAYS):
    """Fit only the location, using the history available at this cutoff."""
    if not starts or not all(isfinite(v) and v >= 0 for v in starts):
        raise ValueError("Invalid starts")
    levels = {d: stock(starts, len(starts), d) for d in delays}
    if not levels[delays[0]] < target < levels[delays[-1]]:
        raise ValueError("Stock outside the model's interior")
    low, high = -12, 12
    for _ in range(60):
        mid = (low + high) / 2
        weights = duration(mid, cv, delays)
        if mix(weights, levels.get) < target:
            low = mid
        else:
            high = mid
    if abs(mix(weights, levels.get) - target) > 1e-7:
        raise ValueError("Stock fit did not converge")
    return weights


def envelope(points, target):
    """Exact sharp extremes of mean y at fixed mean x, using rational inputs.

    Each extreme is a pure delay or a mixture of two. Verify the supporting
    lines against *all* delays as an independent certificate of optimality.
    """
    candidates = []
    for i, j in combinations(points, 2):
        x, y = points[i]
        u, v = points[j]
        if x == u or not min(x, u) <= target <= max(x, u):
            continue
        ratio = (target - x) / (u - x)
        value = y + ratio * (v - y)
        candidates.append((value, i, j, ratio, (v - y) / (u - x)))
    if not candidates:
        raise ValueError("Need distinct stock levels spanning the target")

    # A support line at a vertex might come from only one of the adjacent segments.
    def certified(sign):
        optimum = max(sign * item[0] for item in candidates)
        for item in candidates:
            value, i, j, ratio, slope = item
            if sign * value == optimum and all(
                sign * (y - value - slope * (x - target)) <= 0 for x, y in points.values()
            ):
                return {
                    "gw": round(float(value), 3),
                    "months": [i, j],
                    "second_weight": round(float(ratio), 6),
                }
        raise ValueError("Missing supporting line")

    return {"low": certified(-1), "high": certified(1)}


def opening(starts, weights, month):
    if month < max(weights) or month - min(weights) >= len(starts):
        raise ValueError("Missing monthly start data")
    return mix(weights, lambda d: starts[month - d])


def energy_share(months, ramp):
    """Fraction of a mature year used since a uniformly timed opening in one month.

    'months' is time from the beginning of that month to the end of the period.
    Average the integral of a linear fill curve over all possible opening dates.
    """
    if not isfinite(ramp) or ramp < 0:
        raise ValueError("Invalid ramp")

    def integral(x):
        x = max(0, x)
        if not ramp:
            return x**2 / 2
        return (x**3 - max(x - ramp, 0) ** 3) / (6 * ramp)

    return (integral(months) - integral(months - 1)) / 12


def change_twh(monthly, ramp, share):
    """Change between 2026 and 2027 from the same modeled cohorts. No closures."""
    if ramp > 12 or not all(t in monthly for t in range(JAN27 - 24, JAN28)):
        raise ValueError("Need at most a year of ramp and 36 complete monthly cohorts")
    by_year = {}
    for year in (2025, 2026, 2027):
        start = (year - 2020) * 12
        delta = 0
        for t in range(start, start + 12):
            now = energy_share(JAN28 - t, ramp)
            prior = energy_share(JAN27 - t, ramp)
            earlier = energy_share(JAN27 - 12 - t, ramp)
            delta += annual_twh(monthly[t], share) * (now - 2 * prior + earlier)
        by_year[str(year)] = 0.0 if abs(delta) < 1e-10 else delta
    return rounded({**by_year, "total": sum(by_year.values())})


def changing(starts, old, latest, cut=OCT26):
    paths = scenarios(list(map(float, starts)), old, OCT25, cut, float(latest), JAN27, 30)
    return {
        name: {
            "rate_multiplier": round(rate, 5),
            "operating_gw": round(fsum(flow[JAN27:]), 3),
            "increase_twh_12m_80pct": change_twh(dict(enumerate(flow)), 12, 0.8),
        }
        for name, (rate, flow) in paths.items()
    }


def forecast(history, prior, latest, cv):
    if len(history) != OCT26:
        raise ValueError("Expected January 2020 to October 2026")
    pace = sum(history[-12:]) / 12
    starts = history + [pace] * (JAN28 - OCT26)
    old = fit(history[:OCT25], prior, cv)
    weights = fit(history, latest, cv)

    def annual(w, series=starts):
        return mix(w, lambda d: sum(series[JAN27 - d : JAN28 - d]))

    def points(delays):
        return {d: (stock(starts, OCT26, d), sum(starts[JAN27 - d : JAN28 - d])) for d in delays}

    pairs = points(DELAYS)
    cert = max(72 * x + 100 * y for x, y in pairs.values())
    if cert > 6925 or latest != 58:
        raise ValueError("Numerical premises for the Lean ceiling failed")
    old_pairs = {d: (stock(history, OCT25, d), pairs[d][0]) for d in DELAYS}
    monthly = {t: opening(starts, weights, t) for t in range(JAN27 - 24, JAN28)}
    zero = history + [0] * (JAN28 + 12 - OCT26)
    backlog = annual(weights, zero)
    first = annual(weights)
    # Pull forward only 2028 openings from the original October backlog.
    pull = [opening(zero, weights, t) for t in range(JAN28, JAN28 + 12)]
    earlier = {str(k): first + sum(pull[:k]) for k in range(1, 13)}
    timings = {}
    for offset in (-1, 0, 1):
        cut = OCT26 + offset
        timings[str(offset)] = annual(fit(starts[:cut], latest, cv))
    wide = range(1, 61)
    return {
        "changing_rates": changing(starts, old, latest),
        "november_cut": changing(starts, old, latest, OCT26 + 1),
        "trailing_year": rounded(
            {
                "starts_gw": float(12 * pace),
                "stock_change_gw": float(latest - prior),
                "implied_exits_gw": float(prior + 12 * pace - latest),
            }
        ),
        "stock_check_gw": {
            "oct25_fit_predicts_oct26_given_starts": round(mix(old, lambda d: pairs[d][0]), 3),
            "reported_latest": float(latest),
            "attainable_latest_from_prior": envelope(old_pairs, prior),
        },
        "estimate": rounded(
            {
                "mean_duration_months": mix(weights, float),
                "october_backlog_gw": backlog,
                "later_starts_gw": first - backlog,
                "total_gw": first,
                "short_of_30_gw": 30 - first,
                "backlog_due_in_2028_gw": sum(pull),
                "fraction_of_those_needed": (30 - first) / sum(pull),
            }
        ),
        "quarter_gw": rounded(
            {
                f"Q{q + 1}": sum(monthly[t] for t in range(JAN27 + 3 * q, JAN27 + 3 * q + 3))
                for q in range(4)
            }
        ),
        "sensitivity_gw": rounded(
            {
                "old_fit": annual(old),
                "recent_peak_pace": annual(
                    weights, history + [max(history[-12:])] * (JAN28 - OCT26)
                ),
                "no_new_starts": backlog,
                "half_cv": annual(fit(history, latest, cv / 2)),
                "double_cv": annual(fit(history, latest, cv * 2)),
                "wider_support_1_60": annual(fit(history, latest, cv, wide)),
            }
        ),
        "snapshot_month_offset_gw": rounded(timings),
        "pull_forward_months_gw": rounded(earlier),
        "bounded_mixtures_gw": envelope(pairs, latest),
        "wider_mixtures_gw": envelope(points(wide), latest),
        "lean_certificate": {"delays": len(pairs), "max_lhs": round(float(cert), 6)},
        "increment_twh_by_opening_year": {
            f"{ramp}m_{share}%": change_twh(monthly, ramp, share / 100)
            for ramp in (0, 6, 12)
            for share in (50, 80)
        },
    }


def comparison(result, delivered):
    """Break-even draw with unchanged other loads, no substitution and all grid purchases."""
    base = result["increment_twh_by_opening_year"]["12m_80%"]["total"]
    needs = {"stable": base} | {
        key: row["increase_twh_12m_80pct"]["total"] for key, row in result["changing_rates"].items()
    }
    return {
        name: rounded(
            {
                "increment_twh_at_80pct": demand,
                "residual_twh": delivered - demand,
                "break_even_pct": 80 * delivered / demand,
            }
        )
        for name, demand in needs.items()
    }


def run(root):
    starts, prior, latest, cv, error = construction_inputs(root)
    result = forecast(starts, prior, latest, cv)
    fleet = read("next-supply-results.json")["summary"]["change_2027_twh"]
    result["grid_scenarios"] = {
        k: comparison(result, fleet[k + "_after_5pct_loss"]) for k in ("listed", "adjusted")
    }
    result["max_quarter_discrepancy_gw"] = round(float(error), 4)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(run(args.root), "construction-results.json", args.show)
