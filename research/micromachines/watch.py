"""Exact first-alarm recursion on a synthetic Bernoulli disagreement stream."""

import json
import math
from collections import defaultdict


def watch(horizon, spacing, blocks, before, after, shift, alternative=0.025):
    """At shift=0 the new rate applies from the first opportunity."""
    if not 0 <= shift <= horizon or horizon % (blocks * spacing) or shift % spacing:
        raise ValueError("Align audits, horizon and shift")
    if not 0 <= before <= 1 or not 0 <= after <= 1 or not 0.01 < alternative < 1:
        raise ValueError("Invalid probability")
    hit = math.log(alternative / 0.01)
    miss = math.log((1 - alternative) / 0.99)
    boundary = math.log(20 * blocks)
    state = {0: 1.0}
    alarms = early = skips = lost = 0.0
    period = horizon // spacing // blocks
    for step in range(horizon // spacing):
        trial = step % period + 1
        if trial == 1:
            state = {0: sum(state.values())}
        changed = step * spacing >= shift
        p = after if changed else before
        unchecked = (spacing - 1) * sum(state.values())
        skips += unchecked
        lost += unchecked * p
        next_state = defaultdict(float)
        for count, prob in state.items():
            for bit, weight in ((0, 1 - p), (1, p)):
                k = count + bit
                if k * hit + (trial - k) * miss >= boundary:
                    alarms += prob * weight
                    if not changed:
                        early += prob * weight
                else:
                    next_state[k] += prob * weight
        state = next_state
    if not math.isclose(sum(state.values()) + alarms, 1, abs_tol=1e-10):
        raise ValueError("Missing paths")
    return dict(alarm=alarms, early=early, measurements=horizon - skips, missed=lost)


def report():
    rows = {}
    for label, p, q, shift in (
        ("boundary", 0.01, 0.01, 10000),
        ("stable", 0.0005, 0.0005, 10000),
        ("early", 0.0005, 0.025, 0),
        ("late", 0.0005, 0.025, 5000),
        ("quarter", 0.0005, 0.025, 2500),
        ("last", 0.0005, 0.025, 7500),
    ):
        for spacing in (5, 20, 100):
            for blocks in (1, 2, 5):
                metrics = watch(10000, spacing, blocks, p, q, shift)
                rows[f"{label}/{spacing}/{blocks}"] = {k: round(v, 8) for k, v in metrics.items()}
    return rows


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
