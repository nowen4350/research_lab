"""Rank Chinese tariff targets from the 2018 lists before reading 2019 outcomes."""

import argparse
import hashlib
import json
import logging
from collections import defaultdict
from pathlib import Path

from tariff_inputs import HERE, build, verify

SCALE = 10**9
ECON = list(range(11))
COLUMNS = {
    "trade": ECON,
    "main": ECON + [11, 12],
    "politics": ECON + [11, 12, 13],
    "split": ECON + [14, 15, 16],
}
LOCKED = ("tariff-protocol.md", "target-inputs.json", "tariff_inputs.py", "tariff_rank.py")
SEAL = HERE / "target-prediction.json"


def pairs(rows):
    """Every 2018 listed/unlisted pair in a chapter. Equal chapter weights."""
    groups = defaultdict(lambda: ([], []))
    for i, row in enumerate(rows):
        groups[row["hs"][:2]][row["hit"]].append(i)
    return [(yes, no) for no, yes in groups.values() if yes and no]


def fit(x, w):
    import numpy as np

    ridge = 0.02
    beta = np.zeros(x.shape[1])

    def objective(b):
        return w @ np.logaddexp(0, -(x @ b)) + ridge * (b @ b) / 2

    for _ in range(60):
        z = x @ beta
        p = np.exp(-np.logaddexp(0, z))
        gradient = ridge * beta - x.T @ (w * p)
        if max(abs(gradient)) < 1e-9:
            return beta
        hessian = x.T @ ((w * p * (1 - p))[:, None] * x) + ridge * np.eye(len(beta))
        step = np.linalg.solve(hessian, gradient)
        current = objective(beta)
        for _ in range(32):
            if objective(beta - step) <= current + 1e-15:
                beta -= step
                break
            step *= 0.5
    raise ValueError("Fit did not converge")


def rank(rows):
    import numpy as np

    groups = pairs(rows)
    if not groups:
        raise ValueError("No training pairs")
    raw = np.array([r["x"] for r in rows], dtype=float)
    x = (raw - raw.mean(axis=0)) / np.where(raw.std(axis=0) > 0, raw.std(axis=0), 1)
    diffs = np.vstack([(x[a, None, :] - x[b]).reshape(-1, x.shape[1]) for a, b in groups])
    w = np.concatenate(
        [np.full(len(a) * len(b), 1 / (len(groups) * len(a) * len(b))) for a, b in groups]
    )
    scores = {"value": raw[:, 0], "suppliers": raw[:, 1]}
    betas = {}
    for name, cols in COLUMNS.items():
        beta = fit(diffs[:, cols], w)
        betas[name] = [round(float(v), 8) for v in beta]
        scores[name] = (x[:, cols] @ beta).tolist()
    training = {"chapters": len(groups), "pairs": len(w), "coefficients": betas}
    predictions = []
    for i, r in enumerate(rows):
        row = {k: r[k] for k in ("hs", "industry", "hit", "first", "us")}
        row["scores"] = {k: round(s[i] * SCALE) for k, s in scores.items()}
        row["exposure"] = round(r["x"][13] * SCALE)
        predictions.append(row)
    return training, predictions


def hashes():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in LOCKED}


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def predict(root):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    verify(root)
    info, rows = build(root)
    training, predictions = rank(rows)
    receipt = {
        "sha256": hashlib.sha256(encode(predictions)).hexdigest(),
        "files": hashes(),
        "sample": info,
        "training": training,
    }
    return receipt, predictions


def check(receipt, predictions):
    if (
        receipt != json.loads(SEAL.read_text())
        or receipt["files"] != hashes()
        or hashlib.sha256(encode(predictions)).hexdigest() != receipt["sha256"]
        or len(predictions) != receipt["sample"]["products"]
    ):
        raise ValueError("Predictions or protocol differ from seal")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    receipt, predictions = predict(args.root)
    if SEAL.exists():
        check(receipt, predictions)
    else:
        with SEAL.open("x") as out:
            out.write(json.dumps(receipt, indent=2) + "\n")
    (args.root / "ranks.json").write_bytes(encode(predictions))
    print(receipt["sample"]["products"], "predictions", receipt["sha256"])
