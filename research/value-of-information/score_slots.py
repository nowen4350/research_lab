"""Evaluate committed queue policies on paired synthetic paths."""

import json
import math
import statistics as stats
import sys
from random import Random

import slots


def replay(path, cap, cases, table):
    loss = 0
    for t, k in enumerate(path):
        skip, residual, fee, need = cases[k]
        if table[t][cap][k]:
            if cap < need:
                raise ValueError("Policy overspent")
            cap -= need
            loss += residual + fee
        else:
            loss += skip
    return loss


def paired(x, y):
    diffs = [a - b for a, b in zip(x, y, strict=True)]
    avg = stats.mean(diffs)
    half = 1.96 * stats.stdev(diffs) / math.sqrt(len(diffs))
    return [round(z, 4) for z in (avg, avg - half, avg + half)]


def score():
    if slots.commitment() != json.loads((slots.HERE / "slots-lock.json").read_text()):
        raise ValueError("Protocol or policy drift")
    rows = []
    for domain, cases in slots.CASES.items():
        for surge in (False, True):
            rng = Random(slots.SEEDS[domain] + 10 * surge)
            paths = [slots.draw(slots.model(surge), rng) for _ in range(slots.N)]
            for cap in (slots.CAPACITY[domain], 16):
                policies = slots.policies(domain, surge, cap)
                losses = {
                    name: [replay(path, cap, cases, table) for path in paths]
                    for name, (table, _) in policies.items()
                }
                if cap == 16 and any(v != losses["immediate"] for v in losses.values()):
                    raise ValueError("No-displacement control failed")
                rows.append(
                    dict(
                        domain=domain,
                        surge=surge,
                        capacity=cap,
                        queues=len(paths),
                        means={k: stats.mean(v) for k, v in losses.items()},
                        exact_optimum=float(policies["known"][1]),
                        differences={
                            k: paired(losses[k], losses["immediate"])
                            for k in ("estimated", "known")
                        },
                    )
                )
    return rows


if __name__ == "__main__":
    output = json.dumps(score(), indent=2) + "\n"
    if sys.argv[1:] == ["--check"]:
        if output != (slots.HERE / "slots-results.json").read_text():
            raise SystemExit("Changed scores")
        print(f"Matched {8 * slots.N} queue evaluations across eight settings")
    else:
        print(output, end="")
