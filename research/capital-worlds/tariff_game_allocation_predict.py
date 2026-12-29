"""Conditional membership distributions, given the number listed per stratum.

This is a later oracle exercise. The count is observed, even in a held chapter.
The conditional fit sees individual membership only on the training side.
"""

import argparse
import gzip
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import softmax
from tariff_game_challenge_predict import primary
from tariff_game_fit import menu, splits, standardize
from tariff_game_lock import HERE, digest, private
from tariff_rank import encode

from data.evidence import read

LOCK = HERE / "bargaining-allocation-lock.json"
FILES = (
    "tariff-game-allocation-protocol.md",
    "tariff_game_allocation_predict.py",
    "bargaining-prediction.json",
)
ORIGINAL = (
    "family",
    "schedule",
    "game",
    "game_schedule",
    "no_channel",
    "broad",
    "full",
    "no_reward",
)
FITS = ("pressure", "x", "x_pressure", "x_schedule")


@dataclass(frozen=True)
class Choice:
    rows: np.ndarray
    alternatives: np.ndarray

    @property
    def total(self):
        return int(self.alternatives[0].sum())


def strata(data, listed):
    group = defaultdict(list)
    for i, family in enumerate(data.family):
        group[family, tuple(data.history[i])].append(i)
    choices = []
    for rows in group.values():
        n, k = len(rows), int(listed[rows].sum())
        if k == 0 or k == n:
            continue
        size = comb(n, k)
        if size > 50000:
            raise ValueError("Unexpectedly large set of allocations")
        options = np.zeros((size, n), dtype=int)
        for j, selected in enumerate(combinations(range(n), k)):
            options[j, list(selected)] = 1
        choices.append(Choice(np.array(rows), options))
    if not choices:
        raise ValueError("No informative strata")
    return choices


def conditional(states, choice, *, cancel=False):
    """Average joint event probabilities before conditioning on the total."""
    p = states[choice.rows]
    omit = np.log(p[:, :, 0])
    odds = np.log(p[:, :, 1:].sum(axis=2)) - omit
    joint = choice.alternatives @ odds + omit.sum(axis=0)
    probs = softmax(np.logaddexp.reduce(joint, axis=1))
    if cancel and np.max(abs(softmax(joint, axis=0) - probs[:, None])) > 1e-12:
        raise ValueError("Family preference failed to cancel")
    return probs


def likelihood(x, groups, train, labels):
    """A varying number of alternatives per training event. No intercept."""
    position = np.full(len(x), -1)
    position[train] = np.arange(len(train))
    observations = []
    count = 0
    for g in groups:
        lookup = position[g.rows]
        if min(lookup) < 0:
            raise ValueError("Group crosses the training boundary")
        member = labels[lookup]
        if member.sum() != g.total:
            raise ValueError("Wrong group size")
        z = x[g.rows]
        observations.append(g.alternatives @ z - member @ z)
        count += len(member)
    if not count:
        raise ValueError("No training allocations")
    dx = np.concatenate(observations)
    key = np.repeat(np.arange(len(groups)), [len(m) for m in observations])

    def objective(beta):
        score = dx @ beta
        center = np.full(len(groups), -np.inf)
        np.maximum.at(center, key, score)
        mass = np.exp(score - center[key])
        denom = np.bincount(key, weights=mass)
        loss = (center + np.log(denom)).sum() / count + 0.0025 * (beta @ beta)
        grad = dx.T @ (mass / denom[key]) / count + 0.005 * beta
        return loss, grad

    return objective


def controls(data, groups, train, labels):
    for name, raw in zip(
        FITS,
        (data.pressure[:, None], data.x, np.column_stack((data.x, data.pressure)), data.schedule),
        strict=True,
    ):
        x = standardize(raw, train)
        if not x.shape[1]:
            yield name, np.zeros(len(x)), 0.0
            continue
        objective = likelihood(x, groups, train, labels)
        fit = minimize(
            objective,
            np.zeros(x.shape[1]),
            jac=True,
            method="L-BFGS-B",
            options={"ftol": 1e-14, "gtol": 1e-9, "maxiter": 2000},
        )
        norm = float(abs(fit.jac).max())
        if not fit.success or not norm < 1e-6:
            raise ValueError("Conditional fit failed", name, norm)
        yield name, x @ fit.x, norm


def forecast(data, listed, groups, scheme):
    fitted = {k: [None] * len(groups) for k in FITS}
    norms = []
    visits = np.zeros(len(groups))
    for train, test in splits(data, scheme):
        active = np.isin(np.arange(len(listed)), train)
        target = np.isin(np.arange(len(listed)), test)
        source = [g for g in groups if active[g.rows[0]]]
        keep = [i for i, g in enumerate(groups) if target[g.rows].all()]
        visits[keep] += 1
        for name, index, norm in controls(data, source, train, listed[train]):
            norms.append(norm)
            for i in keep:
                g = groups[i]
                fitted[name][i] = softmax(g.alternatives @ index[g.rows]).tolist()
    if np.any(visits != 1):
        raise ValueError("Missing or duplicate allocation predictions")
    return fitted, {"fits": len(norms), "max_gradient": max(norms)}


def predict(main):
    data = menu(main["rows"])
    listed = np.array(main["labels"]) != 0
    groups = strata(data, listed)
    output = {"groups": [[g.rows.tolist(), g.total] for g in groups], "diagnostics": {}}
    for scheme in ("sector", "refit"):
        fitted, diag = forecast(data, listed, groups, scheme)
        output["diagnostics"][scheme] = diag
        fitted["uniform"] = [[1 / len(g.alternatives)] * len(g.alternatives) for g in groups]
        for name in ORIGINAL:
            states = np.array(main["predictions"][scheme][name])
            cancel = name in ("family", "schedule", "no_channel")
            fitted[name] = [conditional(states, g, cancel=cancel).tolist() for g in groups]
        for model in fitted.values():
            for probabilities, g in zip(model, groups, strict=True):
                if (
                    len(probabilities) != len(g.alternatives)
                    or min(probabilities) <= 0
                    or not abs(sum(probabilities) - 1) < 1e-12
                ):
                    raise ValueError("Invalid allocation probabilities")
        output[scheme] = fitted
    return output


def receipt(output):
    return {
        "files": {k: hashlib.sha256((HERE / k).read_bytes()).hexdigest() for k in FILES},
        "hashes": {k: digest(v) for k, v in output.items()},
        "diagnostics": output["diagnostics"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--root", type=Path)
    source.add_argument("--saved", type=Path)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    output = predict(primary(args.root, args.saved))
    seal = receipt(output)
    if LOCK.exists() and read(LOCK) != seal:
        raise ValueError("Different allocation predictions")
    if args.save:
        parent = private(args.save).parent
        parent.mkdir(parents=True, exist_ok=True)
        with (parent / "allocation.json.gz").open("xb") as f:
            f.write(gzip.compress(encode(output), compresslevel=1, mtime=0))
        with (parent / LOCK.name).open("x") as f:
            f.write(json.dumps(seal, indent=2) + "\n")
    print(len(output["groups"]), "strata", seal["hashes"])
