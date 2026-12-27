"""Produce blocked forecasts and seal private predictions without scoring them."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from risk_data import LEDGER, build
from risk_rules import (
    BLOCKS,
    CLIP,
    EPS,
    FIT_END,
    HERE,
    LEAD_END,
    MODELS,
    PRECISION,
    PRIMARY,
    RIDGE,
    TEST,
    digest,
    plan,
    sha,
)

from data.evidence import read

TARGET = HERE / "risk-predictions.json"


def design(train, test):
    """Only training observations can determine scale or the availability of an input."""
    keep = np.ptp(train, axis=0) > 0
    x = train[:, keep]
    avg = x.mean(axis=0)
    dev = x.std(axis=0)

    def transform(m):
        v = np.clip((m - avg) / dev, -CLIP, CLIP)
        return np.column_stack([np.ones(len(v)), v])

    return transform(x), transform(test[:, keep]), keep


def fit(x, y, lam=RIDGE):
    """Damped Newton updates on summed logistic loss. Column zero is the intercept."""
    if len(y) != len(x) or not 0 < sum(y) < len(y) or lam <= 0 or not np.all(x[:, 0] == 1):
        raise ValueError("Invalid estimation sample")
    beta = np.zeros(x.shape[1])
    penalty = np.full_like(beta, float(lam))
    penalty[0] = 0.0

    def value(b):
        z = x @ b
        return np.sum(np.logaddexp(0, z) - y * z) + np.dot(b, penalty * b) / 2

    for iteration in range(60):
        z = x @ beta
        p = np.exp(-np.logaddexp(0, -z))
        gradient = x.T @ (p - y) + penalty * beta
        if np.max(np.abs(gradient)) < 1e-8:
            return beta, iteration
        h = x.T @ ((p * (1 - p))[:, None] * x) + np.diag(penalty)
        delta = np.linalg.solve(h, gradient)
        fraction = 1.0
        while value(beta - fraction * delta) > value(beta) + 1e-11:
            fraction /= 2
            if fraction < 1e-10:
                raise ValueError("No acceptable update")
        beta -= fraction * delta
    raise ValueError("No convergence")


def forecast(panel, models=None, lam=RIDGE):
    features = MODELS if models is None else models
    predictions = {}
    coefs = {}
    steps = []
    for omit in [None, *BLOCKS]:
        split = "time_region" if omit else "time"
        train = [k for k in sorted(panel.values) if k[2] <= FIT_END and k[3] != omit]
        test = [k for k in sorted(panel.values) if k[2] in TEST and (omit is None or k[3] == omit)]
        if not train or not test:
            raise ValueError("Empty fold")
        for name, columns in features.items():
            use = [k for k in test if name != "lead" or k[2] <= LEAD_END]

            def array(keys, cols=columns):
                return np.array([[panel.values[key][f] for f in cols] for key in keys], dtype=float)

            x, z, keep = design(array(train), array(use))
            if not np.isfinite(x).all() or not np.isfinite(z).all():
                raise ValueError("Nonfinite input")
            for endpoint in PRIMARY:
                # No validation label enters the response vector.
                flags = panel.events[endpoint]
                y = np.array([(gw, yr) in flags for _, gw, yr, _ in train], dtype=float)
                beta, n = fit(x, y, lam)
                steps.append(n)
                coefs[endpoint, omit, name] = dict(
                    zip(np.array(columns)[keep], beta[1:], strict=True)
                )
                probs = np.exp(-np.logaddexp(0, -z @ beta))
                for key, value in zip(use, probs, strict=True):
                    prob = min(1 - EPS, max(EPS, round(float(value), PRECISION)))
                    k = (split, endpoint, name, key)
                    if k in predictions:
                        raise ValueError("Duplicate prediction")
                    predictions[k] = prob
    return predictions, coefs, steps


def seal(panel, predictions, steps):
    if read(HERE / "risk-lock.json") != plan():
        raise ValueError("Changed design")
    lines = [
        [split, target, model, *key, p]
        for (split, target, model, key), p in sorted(predictions.items())
    ]
    inputs = {
        f: sha(HERE / f)
        for f in (
            "risk_data.py",
            "risk_predict.py",
            "risk-evidence.json",
            "../continuity/annual_mines.py",
        )
    }
    old = read(LEDGER)["reuse"]
    saved = read(HERE.parents[1] / old["manifest"])["documents"]
    sources = {name: saved[name]["sha256"] for name in old["entries"]}
    if not lines or not steps:
        raise ValueError("Empty predictions")
    record = {
        "plan": plan()["digest"],
        "files": inputs,
        "previous_sources": digest(sources),
        "numpy": np.__version__,
        "fits": len(steps),
        "max_steps": max(steps),
        "predictions": len(lines),
        "per_model": dict(sorted(Counter(k[2] for k in lines).items())),
        "audit": panel.audit,
        "prediction_digest": digest(lines),
    }
    return {**record, "lock_digest": digest(record)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    panel = build(args.root)
    pred, _, steps = forecast(panel)
    receipt = seal(panel, pred, steps)
    if args.write:
        args.write.write_text(json.dumps(receipt, indent=2) + "\n")
    elif receipt != read(TARGET):
        raise ValueError("Changed predictions")
    print(f"{receipt['fits']} fits, {len(pred)} forecasts, {receipt['prediction_digest']}")


if __name__ == "__main__":
    main()
