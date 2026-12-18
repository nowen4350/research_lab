"""Integrate over every possible pilot and packet draw. No evaluation outcomes here."""

from collections import defaultdict
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
from math import comb, prod

BUDGET = 7
COST = F(1, 50)
COUNTS = range(5)
POLICIES = ("stop", "uniform", "fixed", "uncertainty", "value", "optional")


def loss(p):
    return min(p, 2 * (1 - p))


def high(crossings, total):
    return 3 * (crossings + 1) > 2 * (total + 2)


def predictive(k, j):
    """Beta-binomial probability of j more crossings, given k out of four."""
    return F(comb(k + j, j) * comb(8 - k - j, 4 - j), comb(9, 4))


@cache
def gain(k):
    if k not in COUNTS:
        raise ValueError("Pilot count must be between zero and four")
    after = sum(predictive(k, j) * loss(F(k + j + 1, 10)) for j in COUNTS)
    return loss(F(k + 1, 6)) - after


def draws(hits):
    """Number of distinct four-result subsets with k crossings, for each k."""
    if len(hits) < 4 or any(type(h) is not bool for h in hits):
        raise ValueError("Need four or more binary results")
    yes = sum(hits)
    return tuple(comb(yes, k) * comb(len(hits) - yes, 4 - k) for k in COUNTS)


def chance(others, slots):
    """Exact chance of a slot. Each rival has integer masses below, tied and above."""
    if slots < 0 or any(min(row) < 0 or sum(row) == 0 for row in others):
        raise ValueError("Invalid budget or rank distribution")
    states = {(0, 0): 1}
    for below, equal, above in others:
        new = defaultdict(int)
        for (a, t), mass in states.items():
            if below:
                new[a, t] += mass * below
            if equal:
                new[a, t + 1] += mass * equal
            if above and a + 1 < slots:  # Discard losses, retain the full denominator.
                new[a + 1, t] += mass * above
        states = new
    favorable = sum(F(min(slots - a, t + 1), t + 1) * w for (a, t), w in states.items())
    return F(favorable, prod(sum(row) for row in others))


def ranking(pilots, scores, slots):
    """Condition on one task's pilot count. Average only over the other tasks."""
    result = {task: {} for task in pilots}
    for cutoff in set(scores):
        rivals = {}
        for task, weights in pilots.items():
            below = sum(weights[k] for k in COUNTS if scores[k] < cutoff)
            equal = sum(weights[k] for k in COUNTS if scores[k] == cutoff)
            rivals[task] = below, equal, sum(weights) - below - equal
        for task in pilots:
            result[task][cutoff] = chance(
                [r for other, r in rivals.items() if other != task], slots
            )
    return {task: [table[s] for s in scores] for task, table in result.items()}


def allocations(pilots, slots):
    if not pilots or not 0 <= slots <= len(pilots):
        raise ValueError("Budget exceeds the number of comparisons or invalid pilot set")
    fixed = set(sorted(pilots, key=lambda key: sha256(key.encode()).digest())[:slots])
    gains = [gain(k) for k in COUNTS]
    value = ranking(pilots, gains, slots)
    uncertain = ranking(pilots, [(k + 1) * (5 - k) for k in COUNTS], slots)
    return {
        task: {
            "stop": [F(0)] * 5,
            "uniform": [F(slots, len(pilots))] * 5,
            "fixed": [F(task in fixed)] * 5,
            "uncertainty": uncertain[task],
            "value": value[task],
            # Skipping unprofitable packets cannot displace a profitable one.
            "optional": [value[task][k] if gains[k] > COST else F(0) for k in COUNTS],
        }
        for task in pilots
    }


def forecast(pilot, packet, selection):
    """Marginal probabilities suffice for the additive loss. Every weight is exact."""
    read = up = down = predicted = initial = F()
    for k, mass in enumerate(pilot):
        before = high(k, 4)
        weight = F(mass, sum(pilot))
        initial += weight * before
        bought = weight * selection[k]
        read += bought
        predicted += bought * gain(k)
        for j, count in enumerate(packet):
            if high(k + j, 8) != before:
                if before:
                    down += bought * F(count, sum(packet))
                else:
                    up += bought * F(count, sum(packet))
    return {
        "packets": read,
        "forecast_high": initial + up - down,
        "up": up,
        "down": down,
        "predicted_gross_gain": predicted,
    }


def predict(pilot, packet, slots=BUDGET):
    if pilot.keys() != packet.keys():
        raise ValueError("Pilot and packet tasks differ")
    weights = {task: draws(hits) for task, hits in pilot.items()}
    choices = allocations(weights, slots)
    # Packet values enter only after every selection rule has been evaluated.
    predictions = {
        task: {
            method: forecast(weights[task], draws(packet[task]), probabilities)
            for method, probabilities in methods.items()
        }
        for task, methods in choices.items()
    }
    for method in POLICIES:
        spend = sum(item[method]["packets"] for item in predictions.values())
        if not 0 <= spend <= slots or (method not in ("stop", "optional") and spend != slots):
            raise ValueError(f"Inconsistent budget for {method}")
    return predictions


if __name__ == "__main__":
    print("Pilot hits    Forecast    Expected gain    Buy at cost 0.02")
    for count in COUNTS:
        decision = "high" if high(count, 4) else "low"
        print(f"{count:>10}  {decision:>10}  {gain(count)!s:>15}  {gain(count) > COST!s:>16}")
