"""Score alert policies after verifying the schedule-only decisions and both sealed inputs."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

from dispatch import BUDGETED, FEE, POLICIES, freeze, read
from flights import HERE, ROOT


def choices(row, model, signal):
    """Reservation and alert probabilities. Random uses its exact daily inclusion rate."""
    default, updated = model["default"], model["response"][signal] if signal is not None else False
    return {
        **{p: (row[p], default + row[p] * (updated - default)) for p in BUDGETED},
        "schedule": (0, default),
        "wait": (0, False),
        "alert": (0, True),
        "all": (1, updated),
        "simple": (1, signal is not None and signal >= 3),
    }


def per_hundred(total, n):
    return 100 * F(total, n)


def breakdown(groups, total, n):
    rows, omitted = {}, []
    for key, (size, graded, gain) in sorted(groups.items()):
        rows[key] = {
            "scheduled": size,
            "graded": graded,
            "gain_per_100_vs_random": per_hundred(gain, size),
        }
        if size < n:
            omitted.append(per_hundred(total - gain, n - size))
    return rows, [min(omitted), max(omitted)] if omitted else None


def switches(plan, departures, arrivals):
    """Exploratory explanation. Hold fixed the two lists and all contingent actions."""
    groups = defaultdict(Counter)
    for key, row in plan["reservations"].items():
        who = ("neither", "near_only", "value_only", "both")[2 * row["value"] + row["near"]]
        counts = groups[who]
        counts["flights"] += 1
        model = plan["rules"][row["context"]]
        counts["predicted_gross"] += model["gain"]
        signal, y = departures[key], arrivals[key]
        if signal is None or y is None:
            continue
        counts["graded"] += 1
        before, after = model["default"], model["response"][signal]
        counts["gross"] += (after - before) * (3 if y else -1)
        for kind, changed in (("added", after and not before), ("removed", before and not after)):
            counts[kind] += changed
            counts[f"{kind}_late"] += changed and y
    return dict(groups)


def summary(plan, departures, arrivals):
    rows = plan["reservations"]
    if not rows or rows.keys() != departures.keys() or rows.keys() != arrivals.keys():
        raise ValueError("Test observation IDs must exactly match the nonempty schedule")
    policies = {p: Counter() for p in POLICIES}
    unresolved = {p: [F(), F()] for p in POLICIES}
    by_day, by_dest, by_route = (defaultdict(lambda: [0, 0, F()]) for _ in range(3))
    no_signal, no_arrival, late = 0, 0, 0

    for key, row in rows.items():
        day, origin, dest, *_ = key.split("/")
        model = plan["rules"][row["context"]]
        signal, y = departures[key], arrivals[key]
        if signal is not None and (type(signal) is not int or signal not in range(5)):
            raise ValueError("Invalid departure bin")
        if y is not None and type(y) is not bool:
            raise ValueError("Invalid arrival indicator")
        eligible = signal is not None
        graded = eligible and y is not None
        no_signal += not eligible
        no_arrival += eligible and y is None
        late += graded and y
        actions = choices(row, model, signal)
        losses = {}
        for p, (slot, alert) in actions.items():
            tally = policies[p]
            tally["slots"] += slot
            if p in BUDGETED:
                tally["predicted_net"] += slot * (model["gain"] - FEE)
            alarm = alert if graded and not y else 0
            miss = 1 - alert if graded and y else 0
            tally["false_alarms"] += alarm
            tally["misses"] += miss
            tally["alerts"] += alert if graded else 0
            tally["changes"] += abs(alert - model["default"]) if graded else 0
            losses[p] = alarm + 3 * miss + slot * FEE
            tally["loss"] += losses[p]
            if eligible and y is None:
                # One unknown arrival applies to both actions. Fee differences are already in loss.
                delta = alert - actions["value"][1]
                unresolved[p][0] += min(delta, -3 * delta)
                unresolved[p][1] += max(delta, -3 * delta)
        for group in (by_day[day], by_dest[dest], by_route[f"{origin}-{dest}"]):
            group[0] += 1
            group[1] += graded
            group[2] += losses["random"] - losses["value"]

    n = len(rows)
    if no_signal + no_arrival == n:
        raise ValueError("No gradeable arrivals")
    gains = {p: policies[p]["loss"] - policies["value"]["loss"] for p in POLICIES}
    bounds = {
        p: [per_hundred(gains[p] + extra, n) for extra in unresolved[p]]
        for p in POLICIES
        if p != "value"
    }
    for p, tally in policies.items():
        saving = policies["schedule"]["loss"] - tally["loss"]
        tally["loss_per_100"] = per_hundred(tally["loss"], n)
        tally["net_saved_per_100"] = per_hundred(saving, n)
        if p in BUDGETED:
            tally["predicted_net_per_100"] = per_hundred(tally.pop("predicted_net"), n)
            tally["break_even_fee"] = saving / tally["slots"] + FEE if tally["slots"] else None
    primary = gains["random"]
    destinations, omit_dest = breakdown(by_dest, primary, n)
    routes, _ = breakdown(by_route, primary, n)
    _, omit_day = breakdown(by_day, primary, n)
    wins = sum(row["gain_per_100_vs_random"] > 0 for row in destinations.values())
    return {
        "scheduled": n,
        "no_departure": no_signal,
        "no_arrival_after_departure": no_arrival,
        "graded": n - no_signal - no_arrival,
        "late": late,
        "days": len(by_day),
        "policies": policies,
        "value_gain_per_100": {p: per_hundred(gains[p], n) for p in ("random", "near", "schedule")},
        "wins_vs_random_by_destination": wins,
        "beats_schedule": gains["schedule"] > 0,
        "advance": wins >= 6 and min(gains[p] for p in ("schedule", "near", "random")) > 0,
        "primary_omit_day": omit_day,
        "primary_omit_destination": omit_dest,
        "value_gain_per_100_including_missing_arrivals": bounds,
        "destinations": destinations,
        "routes": routes,
        "exploratory_switches_if_checked": switches(plan, departures, arrivals),
    }


def rounded(value):
    if isinstance(value, F):
        return int(value) if value.denominator == 1 else round(float(value), 6)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return value


def evaluate(root, *, check=False):
    plan, manifest = freeze(root, check=True)
    observations = []
    for name in ["departures", "arrivals"]:
        rows, checksum = read(root, name)
        if checksum != manifest["observations_sha256"][name]:
            raise ValueError(f"Changed evaluation partition {name}")
        observations.append(rows)
    results = rounded(summary(plan, *observations))
    if check and results != json.loads((HERE / "results.json").read_bytes()):
        raise ValueError("Scores differ from the published results")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    r = evaluate(args.root, check=args.check)
    if args.check:
        print(
            f"Verified {r['scheduled']} flights, {r['graded']} graded, {len(r['routes'])} routes, "
            f"{r['days']} days and {len(r['policies'])} policies."
        )
    else:
        print(json.dumps(r, indent=2))
