"""Integrate deployment outcomes and count calibration failures by setting."""

import json
import math
from fractions import Fraction
from statistics import fmean

from rare import BUDGET, CALIBRATION, DRAWS, HERE, LIMIT, actions, allowed, bound, mismatch, seal


def changes(row, rate):
    responses = actions(row, rate)
    before = responses["negative"][1] + responses["positive"][0]
    abstain = sum(responses["unresolved"])
    if row.fallback == "unresolved":
        return -before, 1 - abstain
    opposite = int(row.fallback == "negative")
    after = sum(a[opposite] for a in responses.values())
    return after - before, -abstain


def evaluate(rows, masks, calibration, future, n):
    log_success = 0.0
    failures = 0
    ticks = wrong = unresolved = Fraction(0)
    for r, m in zip(rows, masks, strict=True):
        if mismatch(r, future) > LIMIT:
            failures |= m
            q = (1 - float(mismatch(r, calibration))) ** n
            log_success += math.log1p(-q) if q < 1 else -math.inf
        w = r.weight * Fraction(m.bit_count(), DRAWS)
        ticks += w * r.ticks
        err, blank = changes(r, future)
        wrong += w * err
        unresolved += w * blank
    return [
        -math.expm1(log_success),
        failures.bit_count(),
        float(ticks),
        float(wrong),
        float(unresolved),
    ]


def report():
    groups, masks, lock = seal()
    if lock != json.loads((HERE / "rare-lock.json").read_bytes()):
        raise ValueError("Calibration decisions changed")
    by_case = {}
    # Same masks in both deployment laws. Bounded either accepts or disables a whole stratum.
    summary = {}
    for rate in CALIBRATION:
        for n in BUDGET:
            for future in (rate, 50):
                name = f"{rate}/{n}/{future}"
                by_case[name] = [
                    evaluate(rows, masks[k, rate, n], rate, future, n) for k, rows in groups
                ]
                for policy in ("empirical", "bounded"):
                    outcomes = [
                        scores if policy == "empirical" or allowed(len(rows), n) else [0] * 5
                        for (_, rows), scores in zip(groups, by_case[name], strict=True)
                    ]
                    failure, observed, ticks, wrong, unresolved = zip(*outcomes, strict=True)
                    summary[name + "/" + policy] = [
                        float(f"{v:.9g}")
                        for v in (
                            max(failure),
                            max(observed) / DRAWS,
                            fmean(ticks),
                            fmean(wrong),
                            fmean(unresolved),
                        )
                    ]
    return dict(
        settings=[k for k, _ in groups],
        contexts=[len(r) for _, r in groups],
        bounds={
            n: {k: round(bound(k, n), 9) for k in sorted({len(r) for _, r in groups})}
            for n in BUDGET
        },
        summary=summary,
        failures={
            key: [[float(f"{p:.8g}"), m] for p, m, *_ in vals] for key, vals in by_case.items()
        },
    )


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True))
