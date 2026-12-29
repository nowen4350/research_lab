"""Build every prediction before scoring. No performance statistics here."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np
from tariff_game_fit import INDEPENDENT, menu, predict_fold, splits
from tariff_game_inputs import rebuild
from tariff_game_lock import SCHEMES, SEAL, check, private, receipt
from tariff_game_model import GAMES, PRIORITY, continuation, log_probs, response
from tariff_rank import encode

REGIMES = ("no_channel", "broad", "full")


def fit_indices(data, labels, scheme):
    n = len(data.x)
    visits = np.zeros(n)
    results = {}
    folds = []
    norms = []
    for train, test in splits(data, scheme):
        overlap = np.intersect1d(data.industry[train], data.industry[test])
        if scheme == "industry" and len(overlap):
            raise ValueError("Shared industry")
        if scheme != "refit" and np.intersect1d(data.chapter[train], data.chapter[test]).size:
            raise ValueError("Shared chapter")
        visits[test] += 1
        folds.append([len(train), len(test), len(overlap)])
        for name, index, norm in predict_fold(data, train, test, labels[train]):
            results.setdefault(name, np.full((n, 2), np.nan))[test] = index
            norms.append(norm)
    if not np.all(visits == 1) or not all(np.isfinite(x).all() for x in results.values()):
        raise ValueError("Incomplete or duplicate predictions")
    return results, {"folds": folds, "fits": len(norms), "max_gradient": max(norms)}


def play(data, indices, scenario, subset, pressure, *, frozen=None):
    model = scenario if scenario in GAMES else "game"
    terms = continuation(GAMES[model], data.vulnerability[subset], pressure, frozen=frozen)
    access = True if scenario == "broad" else False if scenario in REGIMES else data.first[subset]
    key = "game_schedule" if scenario == "game_schedule" else model
    return response(
        indices[key][subset], terms, data.prior[subset], access, full=scenario == "full"
    )


def paths(data, indices, scenario, observed):
    """Cost axes are delayed product, priority, reward rule, US move."""
    delayed = data.pressure == 0.5
    if not delayed.any():
        raise ValueError("No delayed May proposals")
    costs = np.empty((int(delayed.sum()), 2, 2, 3))
    residual = 0.0
    for rule, reference in enumerate((None, 0.5)):
        for move, u in enumerate((0.0, 0.5, 1.0)):
            r = play(data, indices, scenario, delayed, u, frozen=reference)
            residual = max(residual, float(abs(r.residual).max()))
            costs[:, :, rule, move] = r.cost
            if u == 0.5 and (
                not np.array_equal(r.probabilities, observed.probabilities[delayed])
                or not np.array_equal(r.cost, observed.cost[delayed])
            ):
                raise ValueError("Different local predictions at the observed move")
    return costs, residual


def forecast(data, labels, scheme):
    indices, diagnostics = fit_indices(data, labels, scheme)
    probabilities = {}
    costs = {}
    residual = 0.0
    for name, index in indices.items():
        if name in GAMES or name == "game_schedule":
            continue
        shift = 0 if name in INDEPENDENT else PRIORITY[None, :, None]
        probabilities[name] = np.exp(log_probs(index[:, None, :] + shift))

    for name in (*GAMES, *REGIMES, "game_schedule"):
        pred = play(data, indices, name, slice(None), data.pressure)
        residual = max(residual, float(abs(pred.residual).max()))
        probabilities[name] = pred.probabilities
        if name == "game":
            rival = play(data, indices, name, slice(None), data.pressure, frozen=data.pressure)
            for field in ("probabilities", "posterior", "success_high", "cost"):
                if not np.array_equal(getattr(pred, field), getattr(rival, field)):
                    raise ValueError("Observed incentive mismatch")
        if name != "game_schedule" and (name == "game" or scheme == "sector"):
            costs[name], error = paths(data, indices, name, pred)
            residual = max(residual, error)
    for name, p in probabilities.items():
        if not np.all((p > 0) & (p <= 1)) or not np.all(abs(p.sum(axis=-1) - 1) < 1e-12):
            raise ValueError("Invalid probabilities", name)
    diagnostics.update(
        max_residual=residual,
        observed_equal=len(labels) * 2,
        delayed=int(sum(data.pressure == 0.5)),
    )
    return indices, probabilities, costs, diagnostics


def predict(rows, labels):
    data = menu(rows)
    bundle = {"rows": rows, "labels": labels, "diagnostics": {}}
    for group in ("predictions", "indices", "costs"):
        bundle[group] = {}
    for scheme in SCHEMES:
        indices, probabilities, costs, diagnostics = forecast(data, np.array(labels), scheme)
        bundle["diagnostics"][scheme] = diagnostics
        for name, block in (("indices", indices), ("predictions", probabilities), ("costs", costs)):
            bundle[name][scheme] = {key: a.tolist() for key, a in block.items()}
    return bundle


def save(bundle, directory):
    path = private(directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(gzip.compress(encode(bundle), compresslevel=1, mtime=0))
    with (path.parent / SEAL.name).open("x") as f:
        f.write(json.dumps(receipt(bundle), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", required=True, type=Path)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    bundle = predict(*rebuild(args.root))
    if SEAL.exists():
        check(bundle)
    if args.save:
        save(bundle, args.save)
    print(len(bundle["rows"]), "products", receipt(bundle)["sha256"])
