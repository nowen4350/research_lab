"""Freeze every decision for small, synthetic review queues before scoring."""

import hashlib
import json
from collections import Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from random import Random

HERE = Path(__file__).parent
HORIZON = 8
# Each case is (loss if skipped, residual loss, check fee, slots required).
CASES = {
    "shipment": ((1, 0, 1, 1), (4, 1, 1, 1), (7, 1, 1, 1), (15, 2, 1, 1)),
    "reread": ((2, 1, 2, 1), (6, 2, 2, 1), (11, 2, 2, 2), (20, 4, 2, 2)),
}
CAPACITY = {"shipment": 3, "reread": 5}
NORMAL = (3, 4, 2, 1)
SURGE = (1, 1, 3, 5)
N = 5000
SEEDS = {"shipment": 140131, "reread": 140132}


def draw(weights, rng):
    return tuple(rng.choices(range(len(w)), weights=w)[0] for w in weights)


def model(surge):
    return tuple(SURGE if surge and t >= 5 else NORMAL for t in range(HORIZON))


def train(seed):
    # Estimated policy sees only historical stable queues, even during a surge.
    rng = Random(seed + 100)
    counts = Counter(k for _ in range(48) for k in draw(model(False), rng))
    return (tuple(counts[k] + 1 for k in range(4)),) * HORIZON


def plan(cases, weights, capacity, greedy=False):
    @cache
    def loss(t, left):
        if t == len(weights):
            return F(0)
        w = weights[t]
        return sum(n * decision(t, left, k)[1] for k, n in enumerate(w)) / sum(w)

    def decision(t, left, k):
        skip, residual, fee, need = cases[k]
        wait = skip + loss(t + 1, left)
        if need > left:
            return False, wait
        take = residual + fee + loss(t + 1, left - need)
        chosen = residual + fee < skip if greedy else take < wait
        return chosen, take if chosen else wait

    table = [
        [[decision(t, left, k)[0] for k in range(len(cases))] for left in range(capacity + 1)]
        for t in range(len(weights))
    ]
    return table, loss(0, capacity)


def policies(domain, surge, capacity):
    cases = CASES[domain]
    true = model(surge)
    return {
        "immediate": plan(cases, true, capacity, greedy=True),
        "estimated": plan(cases, train(SEEDS[domain]), capacity),
        "known": plan(cases, true, capacity),
    }


def commitment():
    forecasts = {}
    for domain in CASES:
        for surge in (False, True):
            for cap in (CAPACITY[domain], 16):
                for name, (table, _) in policies(domain, surge, cap).items():
                    forecasts[f"{domain}/{surge}/{cap}/{name}"] = table
    return {
        "tables": len(forecasts),
        "sha256": hashlib.sha256(json.dumps(forecasts, sort_keys=True).encode()).hexdigest(),
        "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "protocol": hashlib.sha256((HERE / "slots-protocol.md").read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(commitment(), indent=2))
