"""Exploratory challenges to the shipment interpretation. Nothing here changes locked scores."""

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from statistics import quantiles

import numpy as np
from tariff_inputs import TRAIN, china
from trade_signal_data import CN, JP, Market, Route, inputs
from trade_signal_events import Event, counts, event, exposed
from trade_signal_fit import HUBS, SCALE, YEARS, growth
from trade_signal_prior import band
from trade_signal_score import Scored, gather, pair_score, rounded

ZERO = Route(0, 0)


@dataclass(frozen=True)
class Pair:
    year: int
    hs: str
    base: Market
    end: Market
    event: Event

    @property
    def full(self):
        return self.event.covers()


def observed(data, years, *, tonnes=10, dollars=100_000, threshold=30, miss=0):
    """Vary starting eligibility. Allow known-weight sums only in explicit gap stresses."""
    for year in years:
        for hs, b in data[year - 1].items():
            e = data[year].get(hs)
            if (
                not b.us.kg
                or b.us.kg < 1000 * tonnes
                or b.us.usd < dollars
                or not e
                or e.us.kg is None
                or 100 * b.gap > miss * b.usd
                or 100 * e.gap > miss * e.usd
            ):
                continue
            r = event(b, e, threshold)
            yield Pair(year, hs, b, e, Event(r.loss, r.fall, e.kg - b.kg))


def basic(pairs):
    pairs = list(pairs)
    losses = [p for p in pairs if p.event.loss]
    if not losses:
        raise ValueError("No complete losses for comparison")
    return {
        "complete": len(pairs),
        "loss": len(losses),
        "gain": sum(p.event.change > 0 for p in losses),
        "half": sum(p.event.covers(1, 2) for p in losses),
        "full": sum(p.full for p in losses),
        "mean_fraction": rounded(
            sum(min(1, max(0, p.event.change / p.event.fall)) for p in losses) / len(losses)
        ),
    }


def coverage(data, years):
    """Simple extremes include all uncertain US losses in each conditional denominator."""
    result = Counter()
    for t in years:
        for k, b in data[t - 1].items():
            if not exposed(b):
                continue
            e = data[t].get(k)
            r = event(b, e)
            result["material"] += 1
            result["base_missing"] += int(b.gap > 0)
            result["base_alt_usd"] += b.usd
            result["base_alt_unweighed_usd"] += b.gap
            for name in ["any"] if b.gap else ["any", "eligible"]:
                result[name + "_unknown_us"] += int(r.loss is None)
                if not r.loss:
                    continue
                result[name + "_loss"] += 1
                result[name + "_unknown_change"] += int(r.change is None)
                result[name + "_full"] += int(r.covers() is True)
                # Even zero kg on every unweighed outside flow at follow-up can suffice.
                guaranteed = not b.gap and e.kg - b.kg >= r.fall
                impossible = not e.gap and e.kg - b.kg < r.fall
                result[name + "_min"] += int(guaranteed)
                result[name + "_max"] += int(not impossible)
    for name in ("any", "eligible"):
        missing = result[name + "_unknown_us"]
        n = result[name + "_loss"] + missing
        result[name + "_bounds"] = [
            rounded(result[name + "_min"] / n),
            rounded((result[name + "_max"] + missing) / n),
        ]
    return dict(result)


def missing_score(data, predictions, j):
    """Unknown kg between zero and a multiple of the observed market mass per dollar.

    Adversarially choose binary outcomes wherever both are still possible. The same
    fixed predictions cover all cases. US loss is known on this denominator.
    """
    alternatives = {f: [] for f in (2, 10, 100, 1000, None)}
    for t in YEARS:
        for r, p in predictions[t][j]["full"]:
            e = data[j][t].get(r.hs)
            change = event(r.base, e)
            if not change.loss:
                continue
            need = change.fall + r.base.kg - e.kg
            value, mass = e.usd + e.us.usd - e.gap, e.kg + e.us.kg
            for f, results in alternatives.items():
                options = [int(need <= 0)]
                if e.gap and need > 0 and (not f or not mass or need * value <= f * e.gap * mass):
                    options.append(1)
                gains = [
                    (p["pool"] / SCALE - v) ** 2 - (p["supply"] / SCALE - v) ** 2 for v in options
                ]
                results.append((min(options), max(options), min(gains), max(gains)))
    report = {}
    for f, results in alternatives.items():
        n = len(results)
        lo, hi, worst, best = map(sum, zip(*results, strict=True))
        report[str(f or "unrestricted")] = {
            "n": n,
            "full": [lo, hi],
            "gain": [rounded(worst / n), rounded(best / n)],
        }
    return report


def differences(b, e):
    for i in b.outside.keys() | e.outside.keys():
        a = b.outside.get(i, ZERO)
        z = e.outside.get(i, ZERO)
        yield i, z.kg - a.kg, a, z


def attribution(p):
    """Every decline counts. Disallow certain positive contributions in each stress."""
    u, d, g = p.base.us, p.event.fall, p.event.change
    flags = Counter()
    gross = 0
    for i, delta, a, z in differences(p.base, p.end):
        if delta <= 0:
            continue
        gross += delta
        near = z.kg * u.usd <= 2 * z.usd * u.kg and z.usd * u.kg <= 2 * z.kg * u.usd
        # At most all positive growth could be contemporaneous same-code US inputs.
        via = z.via_kg if z.via_kg is not None else (delta if z.via_usd else 0)
        flags["no_transit_markets"] += delta * (i in HUBS)
        flags["less_possible_us_inflow"] += min(delta, via)
        flags["similar_prices"] += delta * (not near)
        flags["incumbents"] += delta * (a.kg == 0)
        flags["joint"] += delta if not near or i in HUBS or not a.kg else min(delta, via)
    keys = (
        "no_transit_markets",
        "less_possible_us_inflow",
        "similar_prices",
        "incumbents",
        "joint",
    )
    if gross < g or any(flags[k] > gross for k in keys):
        raise ValueError("Invalid growth decomposition")
    return {
        "n": 1,
        "gross_offset": int(gross >= d),
        "net_offset": int(g >= d),
        "value_offset": int(
            u.usd > p.end.us.usd and p.end.usd - p.base.usd >= u.usd - p.end.us.usd
        ),
        "weight_and_value_offset": int(
            g >= d and u.usd > p.end.us.usd and p.end.usd - p.base.usd >= u.usd - p.end.us.usd
        ),
        **{k: int(g - flags[k] >= d) for k in keys},
    }


def world_stress(pairs):
    stats = Counter()
    for p in pairs:
        if not p.event.loss:
            continue
        a, b = p.base.world, p.end.world
        if not a.kg or not b.kg or 100 * a.gap > a.usd or 100 * b.gap > b.usd:
            continue
        # Would outside growth still cover the gap after subtracting other markets' trend?
        adjusted = (p.end.kg - p.event.fall) * a.kg >= p.base.kg * b.kg
        group = "contract" if b.kg < a.kg else "expand_or_flat"
        stats[group] += 1
        stats[group + "_raw"] += int(p.full)
        stats[group + "_adjusted"] += int(adjusted)
        stats[group + "_both"] += int(adjusted and p.full)
    return dict(stats)


def same_origins(base, first, second):
    """Origin by origin minimum of the two changes, debiting declines in either year."""
    one = {i: q for i, q, _, _ in differences(base, first)}
    two = {i: q for i, q, _, _ in differences(base, second)}
    return sum(min(one.get(i, 0), two.get(i, 0)) for i in one.keys() | two.keys())


def durable(data, years):
    result = defaultdict(Counter)
    for p in observed(data, years):
        if not p.event.loss:
            continue
        r = result["retain" if p.full else "catch_up"]
        r["eligible"] += 1
        end = data[p.year + 1].get(p.hs)
        if not end or end.gap:
            continue
        r["observed"] += 1
        fixed = end.kg - p.base.kg >= p.event.fall
        repeat = same_origins(p.base, p.end, end) >= p.event.fall
        if repeat and not (fixed and p.full):
            raise ValueError("Origin floor exceeded net changes")
        r["full"] += int(fixed)
        r["new_growth"] += int(end.kg > p.end.kg)
        r["repeat_origins"] += int(repeat)
        after = event(p.base, end)
        if after.loss is None:
            continue
        r["known_us"] += 1
        r["still_low"] += int(after.loss)
        r["fixed_and_still_low"] += int(fixed and after.loss)
        r["repeat_and_still_low"] += int(repeat and after.loss)
        r["actual_and_still_low"] += int(after.covers() is True)
        r["both_gaps_and_still_low"] += int(fixed and after.covers() is True)
    return dict(result)


def persistence(data):
    """Two complete subsequent years. Never give first-year survivors a fresh denominator."""
    result = {}
    for y in range(2018, 2023):
        r = Counter()
        for p in observed(data, (y,)):
            if not p.full:
                continue
            r["immediate"] += 1
            later = [data[t].get(p.hs) for t in (y + 1, y + 2)]
            if any(not m or m.gap for m in later):
                continue
            r["weighed"] += 1
            kept = [m.kg - p.base.kg >= p.event.fall for m in later]
            r["one"] += int(kept[0])
            r["two"] += int(all(kept))
            if all(m.us.kg is not None for m in later):
                r["known_us"] += 1
                held = all(event(p.base, m).loss for m in later)
                r["both_low"] += int(held)
                r["both_low_and_covered"] += int(held and all(kept))
        result[str(y)] = dict(r)
    return result


def timing_bands(data, predictions, j):
    by_state = defaultdict(list)
    for t in YEARS:
        for r, p in predictions[t][j]["later"]:
            v = r.label("later", data[j][t].get(r.hs))
            if v is not None:
                group = "already" if r.x["filled"] else "short"
                by_state[group].append(Scored(t, r.hs, v, p))
    return {k: rank_subset(v, ["local", "sector", "supply"]) for k, v in by_state.items()}


def rank_subset(rows, models):
    groups = defaultdict(list)
    for r in rows:
        groups[r.year, r.hs[:2]].append(r)
    result = {"n": len(rows), "yes": sum(r.y for r in rows)}
    for model in models:
        pairs = [pair_score(rr, model) for rr in groups.values()]
        n = sum(d for _, d in pairs)
        result["pairs"] = n
        result[model] = rounded(sum(x for x, _ in pairs) / (2 * n)) if n else None
    return result


def breakdown(data, predictions, j):
    groups = defaultdict(list)
    for t in YEARS:
        for r, scores in predictions[t][j]["full"]:
            label = r.label("full", data[j][t].get(r.hs))
            if label is None:
                continue
            row = Scored(t, r.hs, label, scores)
            groups[band(r.base.us.kg, r.base.kg)].append(row)
            groups["concentrated" if r.x["hhi"] >= 0.5 else "dispersed"].append(row)
            groups["at_least_10" if len(r.base.outside) >= 10 else "below_10"].append(row)
    result = {key: rank_subset(v, ["share", "local", "supply"]) for key, v in groups.items()}
    rows = gather(data, predictions, j, "full")
    for key in ("pool", "local", "supply"):
        scores = [r.p[key] / SCALE for r in rows]
        bias = sum(v - r.y for v, r in zip(scores, rows, strict=True)) / len(rows)
        # Ex-post decomposition of MSE. Not a forecast recalibration.
        centered = sum((v - r.y - bias) ** 2 for v, r in zip(scores, rows, strict=True)) / len(rows)
        result[key] = {"mean_error": rounded(bias), "mse_less_bias_squared": rounded(centered)}
    return result


def previous(now, old):
    if old is None:
        return "unknown"
    if not old:
        return "zero"
    if 10 * now >= 13 * old:
        return "jump"
    if 10 * now <= 7 * old:
        return "fall"
    if 10 * abs(now - old) <= old:
        return "steady"
    return "other"


def two_bases(data, predictions, j):
    """Post-hoc denominator stress. Rank the same cases twice with unchanged scores."""
    answer = {}
    for task in ("loss", "full"):
        cells = defaultdict(Counter)
        one, both = [], []
        for t in YEARS:
            for r, p in predictions[t][j][task]:
                end = data[j][t].get(r.hs)
                y = r.label(task, end)
                if y is None:
                    continue
                old = data[j][t - 2].get(r.hs)
                if task == "loss":
                    ref = old.us.kg if old else None
                    category = previous(r.base.us.kg, ref)
                    robust = bool(ref and y and 10 * end.us.kg <= 7 * ref)
                else:
                    ref = old.kg if old and not old.gap else None
                    category = previous(r.base.kg, ref)
                    # Require both earlier totals to be observed for the stricter comparison.
                    if ref is not None and old.us.kg is None:
                        ref, category = None, "unknown"
                    robust = bool(ref and y and end.kg + end.us.kg >= ref + old.us.kg)
                c = cells[category]
                c["observed"] += 1
                c["original"] += int(y)
                if not ref:
                    continue
                c["both_bases"] += int(robust)
                if task == "loss":
                    c["loss_but_at_least_old_us"] += int(y and end.us.kg >= ref)
                one.append(Scored(t, r.hs, y, p))
                both.append(Scored(t, r.hs, robust, p))
        keys = ["count", "share", "local", "sector", "supply"]
        answer[task] = {
            "prior_change": dict(cells),
            "one": rank_subset(one, keys),
            "both": rank_subset(both, keys),
        }
    return answer


def policy(root, data):
    sizes = {**TRAIN, "sept19": 1717, "dec19": 3361}
    inputs(root, tuple(name + ".pdf" for name in sizes))
    lists = {name: {v[:6] for v in china(root / (name + ".pdf"), n)} for name, n in sizes.items()}
    early = lists["jul"] | lists["aug"]
    all18 = set.union(*(lists[k] for k in TRAIN))
    menu = set(data[2017])
    sept, dec = lists["sept19"], lists["dec19"]
    if [len(a & menu) for a in (early, all18, sept, dec - sept)] != [180, 3378, 683, 1631]:
        raise ValueError("Changed tariff strata")
    result = {}
    for y0, y, groupings in (
        (2017, 2019, {"early": early, "other18": all18 - early, "unlisted18": menu - all18}),
        (2018, 2019, {"sept": sept, "deferred": dec - sept, "unlisted19": menu - sept - dec}),
        (2018, 2020, {"sept": sept, "deferred": dec - sept, "unlisted19": menu - sept - dec}),
    ):
        result[f"{y0}_{y}"] = {
            name: counts({k: m for k, m in data[y0].items() if k in keys}, data[y])
            for name, keys in groupings.items()
        }
    return result


def neighborhoods(data, pairs, *, size_ratio=4, share=0.05, trend=0.20):
    """All stable-volume products in the prespecified comparison. No offset in distance."""
    cases, controls = [], defaultdict(list)
    for p in pairs:
        prev = data[p.year - 2].get(p.hs)
        if not prev or prev.gap:
            continue
        a = p.base
        x = (math.log(a.us.kg), a.us.kg / (a.us.kg + a.kg), growth(a.kg, prev.kg))
        if p.event.loss:
            cases.append((p, x))
        elif 10 * abs(p.event.fall) <= a.us.kg:
            controls[p.year, p.hs[:2]].append((p, x))
    limits = (math.log(size_ratio), share, trend)
    matched = []
    for p, x in cases:
        candidates = []
        for q, z in controls[p.year, p.hs[:2]]:
            dx = tuple(a - b for a, b in zip(x, z, strict=True))
            d = [abs(u / v) for u, v in zip(dx, limits, strict=True)]
            if max(d) <= 1:
                candidates.append((sum(v * v for v in d), q.hs, q, dx))
        if candidates:
            matched.append((p, sorted(candidates)))
    return len(cases), matched


def nearest(options):
    return [(p, choices[0][2], choices[0][3]) for p, choices in options]


def contrasts(data, pairs, **options):
    n, groups = neighborhoods(data, pairs, **options)
    return n, nearest(groups)


def assignment(edges):
    """Maximize cardinality, then minimize distance. Bound the gap over all maximum matches."""
    from scipy.optimize import linear_sum_assignment
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching

    if not edges:
        raise ValueError("No feasible controls")
    left, right = (
        {key: j for j, key in enumerate(sorted({e[i] for e in edges}))} for i in range(2)
    )
    m, n = len(left), len(right)
    # All costs are in [0,3] or [-1,1]. One more dummy costs more than the maximum
    # possible change in all real-edge costs, independent of which cases are matched.
    penalty = 4 * (min(m, n) + 1)
    distance = np.full((m, n), np.inf)
    diff = np.zeros((m, n), dtype=int)
    for (a, b), (d, y) in edges.items():
        if not (0 <= d <= 3 and y in (-1, 0, 1)):
            raise ValueError("Invalid match objective")
        distance[left[a], right[b]] = d
        diff[left[a], right[b]] = y
    feasible = np.isfinite(distance)
    matching = maximum_bipartite_matching(csr_matrix(feasible))
    cardinality = int(np.sum(matching != -1))

    def solve(cost):
        augmented = np.column_stack((np.where(feasible, cost, np.inf), np.full((m, m), penalty)))
        x, y = linear_sum_assignment(augmented)
        use = y < n
        if int(use.sum()) != cardinality:
            raise ValueError("Not maximum cardinality")
        return int(diff[x[use], y[use]].sum())

    observed, lo, hi = map(solve, (distance, diff, -diff))
    if not lo <= observed <= hi:
        raise ValueError("Invalid matching bounds")
    return {"pairs": cardinality, "gap_count": observed, "possible_counts": [lo, hi]}


def hurdle(p, q, gain):
    return gain * p.base.us.kg >= p.event.fall * q.base.us.kg


def alternatives(groups):
    """Deliberately select on observed outcomes only for adversarial endpoints."""
    edges = {}
    low = high = 0
    for p, choices in groups:
        gaps = []
        for distance, _, q, _ in choices:
            gap = int(p.full) - int(hurdle(p, q, q.event.change))
            gaps.append(gap)
            edges[(p.year, p.hs), (q.year, q.hs)] = distance, gap
        low += min(gaps)
        high += max(gaps)
    return {
        "feasible_pairs": len(edges),
        "possible_counts_with_reuse": [low, high],
        "distinct": assignment(edges),
    }


def control_follow_up(data, sample):
    result = Counter()
    for p, q, _ in sample:
        if p.year + 1 not in data or p.full or hurdle(p, q, q.event.change):
            continue
        result["initially_short_both"] += 1
        a, b = (data[p.year + 1].get(k.hs) for k in (p, q))
        if not a or not b or a.gap or b.gap:
            continue
        result["observed"] += 1
        result["catch_up"] += int(a.kg - p.base.kg >= p.event.fall)
        result["pseudo_catch_up"] += int(hurdle(p, q, b.kg - q.base.kg))
    return dict(result)


def negative_control(data, pairs, **options):
    n, groups = neighborhoods(data, pairs, **options)
    sample = nearest(groups)
    if not sample:
        raise ValueError("Empty negative control")
    status, ups = Counter(), Counter()
    chapter = defaultdict(list)
    for p, q, _ in sample:
        pseudo = hurdle(p, q, q.event.change)
        status[f"{int(p.full)}{int(pseudo)}"] += 1
        ups[f"{int(p.event.change > 0)}{int(q.event.change > 0)}"] += 1
        chapter[p.hs[:2]].append(int(p.full) - int(pseudo))
    total = status["10"] - status["01"]
    loo = [(total - sum(v)) / (len(sample) - len(v)) for v in chapter.values()]
    return {
        "with_history": n,
        "matched": len(sample),
        "unique_control_years": len({(q.year, q.hs) for _, q, _ in sample}),
        "chapters": len(chapter),
        "mean_signed_logkg_share_growth": [
            rounded(sum(dx[i] for _, _, dx in sample) / len(sample)) for i in range(3)
        ],
        "full_treated_control": dict(status),
        "rise_treated_control": dict(ups),
        "full_gap": rounded(total / len(sample)),
        "drop": [rounded(min(loo)), rounded(max(loo))],
        "assignments": alternatives(groups),
        "follow_up": control_follow_up(data, sample),
    }


def mass_balance(pairs):
    """Physical exposure weights, never letting a gain in one product cover a different one."""
    losses = [p for p in pairs if p.event.loss]
    dropped, covered = Counter(), Counter()
    for p in losses:
        dropped[p.hs[:2]] += p.event.fall
        covered[p.hs[:2]] += max(0, min(p.event.fall, p.event.change))
    if len(dropped) < 2:
        raise ValueError("Need losses in at least two chapters")
    total, filled = dropped.total(), covered.total()
    leave = [(filled - covered[k]) / (total - dropped[k]) for k in dropped]

    def quartiles(values):
        return [round(v / 1000, 3) for v in quantiles(values, n=4, method="inclusive")]

    return {
        "losses": len(losses),
        "us_lost_tonnes_q": quartiles([p.event.fall for p in losses]),
        "outside_change_tonnes_q": quartiles([p.event.change for p in losses]),
        "us_lost_kg": total,
        "matched_kg": filled,
        "share_kg": rounded(filled / total),
        "top_ten_share": rounded(
            sum(sorted((p.event.fall for p in losses), reverse=True)[:10]) / total
        ),
        "leave_one_chapter": [rounded(min(leave)), rounded(max(leave))],
        "equal_chapter": rounded(sum(covered[k] / v for k, v in dropped.items()) / len(dropped)),
    }


def measurement(data, pairs):
    losses = [p for p in pairs if p.event.loss]
    checks = {
        name: basic(observed(data, YEARS, **rule))
        for name, rule in {
            "20pct": {"threshold": 20},
            "50pct": {"threshold": 50},
            "any_size": {"tonnes": 0, "dollars": 0},
            "large": {"tonnes": 100, "dollars": 1_000_000},
            "gaps_1pct": {"miss": 1},
            "gaps_all": {"miss": 100},
        }.items()
    }
    checks["us_remains"] = basic(p for p in pairs if p.end.us.usd)
    checks["no_final_year"] = basic(p for p in pairs if p.year != 2024)
    checks["primary"] = basic(pairs)
    mechanism = Counter()
    for p in losses:
        mechanism.update(attribution(p))
    return {"checks": checks, "growth": dict(mechanism), "world": world_stress(pairs)}


def validate_challenge(s, results):
    for j in (str(CN), str(JP)):
        r = s[j]
        scored = results[j]
        main = r["measurement"]["checks"]["primary"]
        later = r["later"]
        growth = r["measurement"]["growth"]
        for field, task in (("gain", "rise"), ("half", "half"), ("full", "full")):
            if main[field] != scored[task]["positive"] or main["loss"] != scored[task]["n"]:
                raise ValueError("Inconsistent loss cases")
        if (
            growth["net_offset"] != main["full"]
            or growth["gross_offset"] < main["full"]
            or sum(a["full"] for a in later.values()) != scored["later"]["positive"]
            or sum(a["observed"] for a in later.values()) != scored["later"]["n"]
            or sum(r["control"]["full_treated_control"].values()) != r["control"]["matched"]
        ):
            raise ValueError("Coverage mismatch")
        for task, item in r["two_bases"].items():
            groups = item["prior_change"].values()
            if (
                sum(v["observed"] for v in groups) != scored[task]["n"]
                or sum(v["original"] for v in groups) != scored[task]["positive"]
                or item["one"]["n"] != item["both"]["n"]
                or not 0 < item["both"]["yes"] <= item["one"]["yes"]
            ):
                raise ValueError("Earlier exposure denominator")
        for label in ("control", "tighter"):
            matched = r[label]
            details = matched["assignments"]
            unique = details["distinct"]
            follow = matched["follow_up"]
            table = matched["full_treated_control"]
            lo, hi = details["possible_counts_with_reuse"]
            a, b = unique["possible_counts"]
            if not (
                0 < unique["pairs"] <= matched["matched"] <= details["feasible_pairs"]
                and a <= unique["gap_count"] <= b
                and lo <= table.get("10", 0) - table.get("01", 0) <= hi
                and 0 < follow["observed"] <= follow["initially_short_both"] <= table["00"]
            ):
                raise ValueError("Invalid negative control")
        print(
            j,
            "controls",
            r["control"]["matched"],
            "later",
            [(name, a["full"], a["observed"]) for name, a in sorted(later.items())],
        )


def challenge(data, predictions, root):
    result = {"tariff": policy(root, data[CN])}
    for j in (CN, JP):
        panel = data[j]
        pairs = list(observed(panel, YEARS))
        annual = {str(y): counts(panel[y - 1], panel[y]) for y in range(2018, 2025)}
        if sum(annual[str(t)]["full"] for t in YEARS) != sum(
            r.y for r in gather(data, predictions, j, "full")
        ):
            raise ValueError("Mismatched scoring and diagnostic samples")
        result[str(j)] = {
            "annual": annual,
            "mass": {str(t): mass_balance(observed(panel, (t,))) for t in range(2018, 2025)}
            | {"holdout": mass_balance(pairs)},
            "measurement": measurement(panel, pairs),
            "training_missing": coverage(panel, (2019, 2020, 2021)),
            "test_missing": coverage(panel, YEARS),
            "missing_score": missing_score(data, predictions, j),
            "later": durable(panel, (2021, 2022, 2023)),
            "test_loss_cohorts": durable(panel, (2022, 2023)),
            "persistence": persistence(panel),
            "state_ranks": timing_bands(data, predictions, j),
            "control": negative_control(panel, pairs),
            "tighter": negative_control(panel, pairs, size_ratio=2, share=0.025, trend=0.1),
            "slices": breakdown(data, predictions, j),
            "two_bases": two_bases(data, predictions, j),
        }
    return result
