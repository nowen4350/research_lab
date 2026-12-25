"""Disaggregated US import checks. Only public summaries and comparison digests leave memory."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import fsum
from random import Random
from statistics import median

from offset_lock import inputs, verify
from offset_rules import (
    UNITS,
    Base,
    amount,
    average,
    comparison,
    decisions,
    pair,
    panel,
    percent,
    report,
    score,
    seasonal,
    valid,
)
from trade_tape import CHINA, ZERO, combined, read_month


def split(rows):
    return {u.decode(): [r for r in rows if r.line.unit == u] for u in UNITS}


def two(rows):
    return {key: report(part) for key, part in split(rows).items()}


def point(fixed, window, last, this, metric=0):
    rows, missing = score(fixed, window, last, this, metric)
    both = two(rows)
    return {
        "reports": both,
        "decisions": decisions(both),
        "missing": missing,
        "scored": len(rows),
    }, rows


def quantile(samples):
    if not samples:
        return None
    a = sorted(samples)
    return [round(a[int((len(a) - 1) * p)] * 100, 4) for p in (0.1, 0.25, 0.5, 0.75, 0.9)]


def growth(group):
    """Hold the originally screened group fixed as the comparison path moves."""
    out = {}
    for k in [80, 90, 100, 110, 120]:
        loss = [r for r in group if r.line.china * k > 100 * r.china]
        below = [
            r
            for r in loss
            if 2 * 100 * (r.total - r.china) - 2 * k * r.line.outside
            < k * r.line.china - 100 * r.china
        ]
        out[str(k)] = pair(len(below), len(loss))
    return out


def quantities(rows):
    high = [r for r in rows if r.line.group == "high"]
    hit = [r for r in rows if r.shock]
    short = [r for r in rows if r.short]
    missing = sum(r.annual_gap is None for r in short)
    persist = sum(r.annual_gap is not None and 2 * r.annual_gap >= r.deficit for r in short)
    gap_range = [percent(n, len(short)) for n in (persist, persist + missing)]
    return {
        "demand_scaling": growth(hit),
        "any_gain": pair(sum(r.other_gain > 0 for r in hit), len(hit)),
        "full_offset": pair(sum(r.other_gain >= r.loss for r in hit), len(hit)),
        "offset_percentiles": quantile([r.other_gain / r.loss for r in hit]),
        "retention_percentiles": quantile([r.total / r.line.total for r in hit]),
        "growth_cutoff_pct": quantile(
            [(2 * r.total - r.china) / (2 * r.line.total - r.line.china) for r in hit]
        ),
        "year_missing_interval": gap_range,
        "country_peak_inflation_pct": quantile(
            [
                (r.line.outside_peak - max(r.line.outside, r.line.outside_prior)) / r.line.total
                for r in high
            ]
        ),
        "repeated_peak_differences": sum(
            r.line.forecasts()["individual"] > r.line.forecasts()["pooled"] for r in high
        ),
        "constant_vs_peaks": pair(
            sum(r.errors()["individual"] < r.errors()["unchanged"] for r in high), len(high)
        ),
        "no_outside": pair(sum(not r.line.origins for r in high), len(high)),
        "median_heading_difference": average([median(comparison(rows))])
        if comparison(rows)
        else None,
    }


def by_origin(rows, old, base, now):
    """For observed recoveries, remove increments rather than replacing them elsewhere."""
    events = Counter()
    all_shocks = [r for r in rows if r.shock]
    recovered = [r for r in all_shocks if not r.short]
    for r in recovered:
        key = r.line.code
        a, b, c = [book.origin[key] for book in (old, base, now)]
        clipped = established = continuing = outside = extra = 0
        for k, t in c.items():
            if k == CHINA:
                continue
            x = a.get(k, ZERO)[0]
            y = b.get(k, ZERO)[0]
            z = t[0]
            outside += z
            clipped += min(z, max(x, y))
            extra += max(0, z - max(x, y))
            if x or y:
                established += z
            if y:
                continuing += z
        if not (
            clipped <= established <= outside
            and continuing <= established
            and clipped <= r.line.outside_peak
            and clipped + extra == outside
            and outside == r.total - r.china
        ):
            raise ArithmeticError("Origin accounting")
        cutoff = 2 * r.line.outside + r.loss
        if 2 * outside < cutoff:
            raise ArithmeticError("Recovery mismatch")
        events["above_sum_required"] += 2 * r.line.outside_peak < cutoff
        events["observed_above_peak_required"] += 2 * clipped < cutoff
        events["new_to_both_required"] += 2 * established < cutoff
        events["not_in_base_required"] += 2 * continuing < cutoff
        events["still_half_if_quarter_interrupted"] += 3 * outside >= 2 * cutoff
        events["still_half_if_tenth_interrupted"] += 9 * outside >= 5 * cutoff
        events["outside_alone_covers_order"] += outside >= r.line.total
        events["fully_replaced"] += outside + r.china >= r.line.total
        biggest = max([0] + [value[0] - b.get(k, ZERO)[0] for k, value in c.items() if k != CHINA])
        events["largest_increase_required"] += 2 * (outside - biggest) < cutoff
    if not recovered:
        raise ArithmeticError("No recoveries")
    possible = sum(2 * (r.line.outside_peak - r.line.outside) >= r.loss for r in all_shocks)
    return {
        "shock_count": len(all_shocks),
        "enough_at_separate_peaks": possible,
        "recoveries": len(recovered),
        "counts": dict(events),
    }


def valuation(before, now):
    """Keep each continuing origin at its first-window average value per unit.

    Leave entrants at their observed value. An entry carrying only value or only
    quantity is outside this diagnostic, even if other origins look comparable.
    """
    if any((v[0] > 0) != (v[2] > 0) for group in (before, now) for v in group.values()):
        return None
    fixed = within = Fraction(0)
    entrants = 0
    for origin, (q, _, value, _) in now.items():
        if not q:
            continue
        original = before.get(origin, ZERO)
        if original[0]:
            assigned = Fraction(q * original[2], original[0])
            fixed += assigned
            within += value - assigned
        else:
            entrants += value
    if fixed + within + entrants != sum(row[2] for row in now.values()):
        raise ArithmeticError("Unit value decomposition")
    return fixed, entrants, within


def capped_value(before, now, cap):
    """Drop entrants and clip each continuing origin at cap times its old volume."""
    if cap < 1:
        raise ValueError("Use the base or a larger ceiling")
    return sum(
        value * min(Fraction(now.get(k, ZERO)[0], q), cap)
        for k, (q, _, value, _) in before.items()
        if q
    )


def price_sign(rows, base, now):
    totals = Counter()
    for r in rows:
        if not (r.decline and r.nominal > r.line.nominal):
            continue
        totals["higher_value"] += 1
        k = r.line.code
        ans = valuation(base.origin[k], now.origin[k])
        if ans is None:
            totals["unpriced"] += 1
            continue
        fixed, entrants, within = ans
        original = r.line.nominal
        if not (
            10 * r.total <= 9 * r.line.total
            and r.total > 0
            and 9 * r.nominal * r.line.total > 10 * original * r.total
        ):
            raise ArithmeticError("Average value per unit")
        totals["comparable"] += 1
        totals["has_entrant"] += entrants > 0
        last = 0
        for cap in (Fraction(5, 4), 2, 4):
            pool = capped_value(base.origin[k], now.origin[k], cap)
            if not last <= pool <= fixed:
                raise ArithmeticError("Capped unit value")
            totals[f"prior_suffices_cap_{int(cap * 100)}"] += pool > original
            last = pool
        if fixed > original:
            totals["prior_unit_values_suffice"] += 1
        elif fixed + entrants > original:
            totals["also_requires_entrant_value"] += 1
        else:
            if within <= 0:
                raise ArithmeticError("Missing continuing-origin contribution")
            totals["requires_higher_within"] += 1
        if not entrants:
            totals["no_entrant"] += 1
            totals["no_entrant_and_requires_higher_within"] += fixed <= original
    return dict(totals)


def stress(rows):
    """Reuse the observed outside quantities against the earlier order. No causal response."""
    high = [r for r in rows if r.line.group == "high"]
    result = {}
    for name, pool, n, d in [
        ("earlier", lambda r: r.line.outside, 1, 1),
        ("later", lambda r: r.total - r.china, 1, 1),
        ("later_quarter_loss", lambda r: r.total - r.china, 3, 4),
        ("later_double", lambda r: r.total - r.china, 1, 2),
        ("independent_peaks", lambda r: r.line.outside_peak, 1, 1),
    ]:
        counts = [(n * pool(r), d * r.line.total) for r in high]
        fill = [min(1, a / b) for a, b in counts]
        result[name] = {
            "n": len(high),
            "mean_pct": average(fill),
            "percentiles": quantile(fill),
            "enough": sum(a >= b for a, b in counts),
            "at_least_90": sum(10 * a >= 9 * b for a, b in counts),
            "below_half": sum(2 * a < b for a, b in counts),
        }
    return result


def clock(rows, early_base, early_after):
    tally = Counter()
    for r in rows:
        if not r.short:
            continue
        prior = amount(early_base, r.line, 0)
        now = amount(early_after, r.line, 0)
        if None in (prior, now, r.annual_gap):
            continue
        before = now[0] - prior[0]
        later = r.deficit - before - r.annual_gap
        tally["complete"] += 1
        tally["pre_gain"] += before > 0
        tally["pre_gain_covers"] += before >= r.deficit
        tally["late_gain"] += later > 0
        tally["annual_caught_up"] += r.annual_gap <= 0
        tally["would_miss_without_pre_gain"] += r.annual_gap <= 0 and later < r.deficit
    return dict(tally)


def matched(rows, check):
    second = {r.line.code: r for r in check}
    common = [r for r in rows if r.line.code in second]
    same = Counter()
    for r in common:
        other = second[r.line.code]
        same["pairs"] += 1
        same["earlier_qty"] = same["earlier_qty"] + int(r.line.total == other.line.total)
        same["later_qty"] += r.total == other.total
        same["later_china"] += r.china == other.china
        same["same_large_loss"] += r.shock == other.shock
        same["same_below_half"] += r.short == other.short
        same["was_below_half"] += r.short
        same["also_below_half"] += r.short and other.short
        same["high_loss_pair"] += r.shock and other.shock
        same["offset_disagrees_on_shared_loss"] += (
            r.shock and other.shock and r.short != other.short
        )
    return dict(same)


def uncertainty(rows, seed=5301, draws=2000):
    """Resample four-digit headings, keeping the two predictions and realized orders paired."""
    groups = defaultdict(list)
    for r in rows:
        if r.line.group == "high":
            groups[r.line.heading].append(r)
    points = []
    for k in sorted(groups):
        g = groups[k]
        errors = [r.errors() for r in g]
        points.append(
            (
                len(g),
                sum(r.shock for r in g),
                sum(r.short for r in g),
                fsum(x["pooled"] - x["individual"] for x in errors),
                fsum(x["unchanged"] - x["individual"] for x in errors),
            )
        )
    rng = Random(seed)
    n = len(points)
    samples = []
    for _ in range(draws):
        size, hit, below, pool, fixed = [
            sum(items) for items in zip(*rng.choices(points, k=n), strict=True)
        ]
        if not size or not hit:
            raise ArithmeticError("Empty bootstrap group")
        samples.append((below / hit, pool / size, fixed / size))

    def interval(values):
        ranked = sorted(values)
        return [round(100 * ranked[int(p * (draws - 1))], 4) for p in (0.025, 0.975)]

    return {
        "headings": n,
        "draws": draws,
        "seed": seed,
        **{
            key: interval(vals)
            for key, vals in zip(
                [
                    "below_half_pct",
                    "pooled_minus_individual_points",
                    "unchanged_minus_individual_points",
                ],
                zip(*samples, strict=True),
                strict=True,
            )
        },
    }


def seasonal_check(rows, prior):
    """Compare before the test year. Group labels are based on the endpoint, a source of bias."""
    earlier = {}
    for u, part in split(rows).items():

        def changes(g, part=part):
            ranks = [r.line.total / r.line.prior for r in part if r.line.group == g]
            return {
                "n": len(ranks),
                "retention": average([min(1, v) for v in ranks]),
                "median_pct": average([median(ranks)]) if ranks else None,
            }

        group = defaultdict(lambda: defaultdict(list))
        for r in part:
            b = r.line
            if prior.legend[b.code] != (b.desc, b.unit):
                raise ArithmeticError("Earlier line mismatch")
            group[b.heading][b.group].append(min(Fraction(1), Fraction(b.total, b.prior)))
        gap = [
            median(d["high"]) - median(d["low"]) for d in group.values() if d["high"] and d["low"]
        ]
        earlier[u] = {
            "high": changes("high"),
            "low": changes("low"),
            "lower_headings": pair(sum(v < 0 for v in gap), len(gap)),
        }
    return earlier


def held_lines(window):
    result = {}
    for code in ("841510", "841430"):
        selected = [
            k for k, v in window.legend.items() if k.startswith(code.encode()) and v[1] == b"NO"
        ]
        units = window.origin
        if not selected:
            raise ValueError("No comparable control")
        result[code] = {
            "lines": len(selected),
            "total": sum(x[0] for k in selected for x in units[k].values()),
            "china": sum(units[k].get(CHINA, ZERO)[0] for k in selected),
        }
    return result


@dataclass(frozen=True)
class HeldBase(Base):
    """Keep the original general-import label as the comparison definition changes."""

    held: str

    @property
    def group(self):
        return self.held


def keep_general(frame, earlier, base):
    """Use consumption histories within the general frame, even below the original screen.

    Rebuild the denominators on the second basis. The four reference snapshots
    have the same line and unit by construction. General exposure stays fixed.
    """
    out = {}
    missing = Counter()
    for k, r in frame.items():
        a, b = earlier.origin[k], base.origin[k]
        total = sum(x[1] for x in b.values())
        if not valid(a, 1) or not valid(b, 1) or not total:
            missing[r.unit.decode() + "_" + r.group] += 1
            continue
        outside = (a.keys() | b.keys()) - {CHINA}
        out[k] = HeldBase(
            k,
            r.desc,
            r.unit,
            sum(x[1] for x in a.values()),
            total,
            b.get(CHINA, ZERO)[1],
            sum(a.get(j, ZERO)[1] for j in outside),
            sum(max(a.get(j, ZERO)[1], b.get(j, ZERO)[1]) for j in outside),
            sum(x[3] for x in b.values()),
            sum(b.get(j, ZERO)[1] > 0 for j in outside),
            r.group,
        )
    return out, dict(missing)


def fixed_panel(frame, rows, earlier, base, now, last_year, this_year):
    # A zero for Chinese entries for consumption precludes a proportional decline.
    revised, missing = keep_general(frame, earlier, base)
    zero = Counter()
    for k, b in list(revised.items()):
        if b.group == "high" and not b.china:
            zero[b.unit.decode()] += 1
            del revised[k]
    new, absent = score(revised, now, last_year, this_year, 1)
    shared = {r.line.code for r in rows} & {r.line.code for r in new}
    return {
        "invalid_history": missing,
        "high_zero_china": dict(zero),
        "absent": absent,
        "shared": len(shared),
        "general": two([r for r in rows if r.line.code in shared]),
        "consumption": two([r for r in new if r.line.code in shared]),
    }


def follow(root, reader=read_month, *, periods=None):
    checks = {}

    def take(m, monthly=False):
        snapshot = reader(root, m, monthly=monthly)
        checks[m + ("_mo" if monthly else "_yr")] = snapshot.checks
        return snapshot

    a = seasonal(take("202304"), take("202307"))
    b0 = take("202404")
    b = seasonal(b0, take("202407"))
    verify(a, b, inputs(root))
    frame, c = panel(a, b)
    alt, _ = panel(a, b, 1)
    b1 = take("202412")
    old = take("202312")
    early = take("202504")
    now = seasonal(early, take("202507"))
    last = take("202512")
    if periods is not None:
        periods.update({2023: (a, old), 2024: (b, b1), 2025: (now, last)})
    primary, rows = point(frame, now, b1, last)
    consumption, alt_rows = point(alt, now, b1, last, 1)
    keep = {k: v for k, v in alt.items() if k in frame and frame[k].group == v.group}
    comparable, base_cons = point(keep, now, b1, last, 1)
    stable = {r.line.code for r in base_cons}
    same_general = [r for r in rows if r.line.code in stable]
    same_keys = {r.line.code for r in same_general}
    same_cons = [r for r in base_cons if r.line.code in same_keys]
    direct1 = combined([take(f"2024{m:02}", True) for m in (5, 6, 7)])
    direct2 = combined([take(f"2025{m:02}", True) for m in (5, 6, 7)])
    direct_frame, _ = panel(a, direct1)
    direct, dr = point(direct_frame, direct2, b1, last)
    hi_def = split(alt_rows)
    d_def = split(dr)
    by_unit = {}
    for unit, part in split(rows).items():
        by_unit[unit] = {
            "quantities": quantities(part),
            "timing": clock(part, b0, early),
            "origin": by_origin(part, a, b, now),
            "stress": stress(part),
            "valuation": price_sign(part, b, now),
            "matched_consumption": matched(part, hi_def[unit]),
            "matched_months": matched(part, d_def[unit]),
            "heading_resampling": uncertainty(part),
            "high_decline": pair(
                sum(r.deficit > 0 for r in part if r.line.group == "high"),
                sum(r.line.group == "high" for r in part),
            ),
            "mean_retention": {
                g: average([min(1, r.total / r.line.total) for r in part if r.line.group == g])
                for g in ("high", "middle", "low")
            },
        }
    # Earlier annual comparison for exactly the matched lines in their own physical units.
    calendar = {}
    for unit, part in split(rows).items():
        calendar[unit] = {}
        for g in ("high", "low"):
            v = [(amount(old, r.line, 0), amount(b1, r.line, 0)) for r in part if r.line.group == g]
            ratios = [p[0] / q[0] for q, p in v if q and p and q[0] > 0]
            calendar[unit][g] = {
                "lines": len(ratios),
                "median_2024_over_2023_pct": average([median(ratios)]) if ratios else None,
            }
    return {
        "audit": checks,
        "base": c,
        "primary": primary,
        "by_unit": by_unit,
        "consumption": consumption,
        "direct_months": direct,
        "fixed_frame": fixed_panel(frame, rows, a, b, now, b1, last),
        "same_line_labels": {
            "general": two(same_general),
            "consumption": two(same_cons),
            "candidates": comparable["scored"],
        },
        "annual_prior": calendar,
        "earlier_window": seasonal_check(rows, a),
        "outside_controls": {
            "2024": held_lines(b),
            "2025": held_lines(now),
            "2024_direct": held_lines(direct1),
            "2025_direct": held_lines(direct2),
        },
    }
