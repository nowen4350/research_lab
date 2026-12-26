"""Audit the locked contrasts using published sums alone. Extra diagnostics are exploratory."""

from fractions import Fraction as Q
from itertools import product
from statistics import mean

import pilot_screen as rule
from pilot_panel import percent

WINDOWS = (-2, -1, 1, 2)
PILOTS = [city[2] for city in rule.PILOTS]


def share(row, group):
    return Q(row[group], row["total"])


def moved(rows, group, start=-1, end=1):
    def level(t):
        return share(rows[WINDOWS.index(t)], group)

    return level(end) - level(start)


def weights(effects, sizes):
    return sum(a * b for a, b in zip(effects, sizes, strict=True)) / sum(sizes)


def aggregate(rows):
    """Each market keeps its own leader definition."""
    return [{k: sum(r[k] for r in values) for k in values[0]} for values in zip(*rows, strict=True)]


def check_windows(markets, peers, effects):
    for city, values in markets.items():
        for label in ("applications", "watts"):
            series = values[label]
            if len(series) != 4:
                raise ValueError("expected four windows")
            for a in series:
                if (
                    any(type(v) is not int or v < 0 for v in a.values())
                    or a["total"] == 0
                    or min(a["L"], a["X"]) < a["both"]
                    or a["L"] + a["X"] - a["both"] + a["unknown"] > a["total"]
                ):
                    raise ValueError(f"inconsistent portfolio at {city}")
        for w, n in zip(values["watts"], values["applications"], strict=True):
            for k in w:
                if not n[k] <= w[k] <= 10000 * n[k] or (n[k] == 0) != (w[k] == 0):
                    raise ValueError("invalid conversion to watts")
    for pilot in PILOTS:
        a, b, c = [markets[k] for k in [pilot, *peers[pilot]]]
        for group in ("L", "X"):

            def changes(lo=-1, hi=1, unit="watts", g=group, triple=(a, b, c)):
                return [moved(item[unit], g, lo, hi) for item in triple]

            def gap(arr):
                return arr[0] - (arr[1] + arr[2]) / 2

            x, y, z = changes()
            earlier = gap(changes(-2, -1))
            now = gap([x, y, z])
            want = {
                "own": x,
                "vs_first": x - y,
                "vs_second": x - z,
                "relative": now,
                "placebo": earlier,
                "detrended": now - earlier,
                "count": gap(changes(unit="applications")),
                "lag": gap(changes(hi=2)),
            }
            if {k: percent(v) for k, v in want.items()} != effects[pilot][group]:
                raise ValueError("published contrast does not follow from portfolio totals")


def audit(record, peers):
    markets = record["markets"]
    if (
        set(markets) != {*PILOTS, *(k for group in peers.values() for k in group)}
        or len(markets) != 9
    ):
        raise ValueError("nine distinct service cities required")
    check_windows(markets, peers, record["effects"])
    w = {k: v["watts"] for k, v in markets.items()}
    before = [w[k][1]["total"] for k in PILOTS]
    grouped = {}
    for group in ("X", "L", "both"):
        effects = []
        bounds = []
        single = []
        for city in PILOTS:
            pilot, a, b = [w[k] for k in (city, *peers[city])]
            raw = moved(pilot, group)
            pair = [raw - moved(r, group) for r in (a, b)]
            effect = mean(pair)
            effects.append(effect)
            single.append(pair)
            # Deliberately adversarial reassignment of unlinked watts in every period.
            bounds.append(
                (
                    effect
                    - share(pilot[1], "unknown")
                    - mean(share(r[2], "unknown") for r in (a, b)),
                    effect
                    + share(pilot[2], "unknown")
                    + mean(share(r[1], "unknown") for r in (a, b)),
                )
            )
        assignments = list(product(*single))
        grouped[group] = {
            "city_points": [percent(v) for v in effects],
            "mean_points": percent(mean(effects)),
            "weighted_by_pre_watts": percent(weights(effects, before)),
            "omit_city": [percent(mean(effects[:i] + effects[i + 1 :])) for i in range(3)],
            "one_peer_means": [percent(mean(v)) for v in assignments],
            "one_peer_pass": sum(sum(v) > 0 and sum(x > 0 for x in v) >= 2 for v in assignments),
            "unresolved_mean_bounds": [percent(mean(v)) for v in zip(*bounds, strict=True)],
            "unresolved_city_bounds": [list(map(percent, row)) for row in bounds],
            "pool_pilot_change": percent(moved(aggregate([w[k] for k in PILOTS]), group)),
            "pool_peer_change": percent(
                moved(aggregate([w[k] for k in w if k not in PILOTS]), group)
            ),
        }
        if group in ("X", "L"):
            if record["mean"][group] != percent(mean(effects)) or record["decisions"][group] != (
                sum(effects) > 0 and sum(v > 0 for v in effects) >= 2
            ):
                raise ValueError("mean or verdict inconsistent")
            for k, v in zip(PILOTS, effects, strict=True):
                if record["points"][k][group] != percent(v):
                    raise ValueError("score disagrees with totals")
    deltas = []
    for k in PILOTS:
        local, _, mix = markets[k]["tv"]
        benefit = record["points"][k]["M"]
        if abs(local - mix - benefit) > 0.000016:
            raise ValueError("forecast subtraction")
        deltas.append(benefit)
    if abs(mean(deltas) - record["mean"]["M"]) > 0.000011 or record["decisions"]["M"] != (
        mean(deltas) > 1 and sum(v > 1 for v in deltas) >= 2
    ):
        raise ValueError("forecast verdict")
    return {
        "order": PILOTS,
        "pilots_pre_watts": before,
        "pilot_watts": [sum(w[k][i]["total"] for k in PILOTS) for i in (1, 2)],
        "pilot_applications": [
            sum(markets[k]["applications"][i]["total"] for k in PILOTS) for i in (1, 2)
        ],
        "before_share_pct": [percent(Q(v, sum(before))) for v in before],
        "contrasts": grouped,
    }


def build(frame, first, second):
    from pilot_panel import changes, places, summary

    peers = {k[2]: [p[2] for p in frame.peers(k)] for k in rule.PILOTS}
    track = {"peers": peers, "revision_link": changes(first, second)}
    dates = places(frame)
    for label, sample in (("2022", first), ("2025", second)):
        result = summary(frame, sample)
        result["launch_month_excluded"] = sum(
            a.period == dates[a.city] for a in sample.rows.values()
        )
        result["exploration"] = audit(result, peers)
        track[label] = result
    return track
