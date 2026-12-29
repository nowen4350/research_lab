"""Second commitment. Use frozen indices and ranks, never exclusion annexes."""

import argparse
import gzip
import hashlib
import json
from dataclasses import replace
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from tariff_game_fit import design, fit, menu, splits
from tariff_game_inputs import annual, rebuild
from tariff_game_lock import HERE, check, digest, private
from tariff_game_model import ATTEMPT, PRIORITY, SUCCESS, Game, continuation, log_probs, response
from tariff_game_predict import paths, play, predict
from tariff_rank import SCALE, encode

from data.evidence import read

SECOND = HERE / "bargaining-challenge-lock.json"
SOURCES = (
    "tariff-game-challenge-protocol.md",
    "bargaining-awards.json",
    "bargaining-prediction.json",
    "tariff_game_challenge_predict.py",
)


def commitment(extension):
    return {
        "files": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in SOURCES},
        "hashes": {k: digest(v) for k, v in extension.items()},
    }


def primary(root, saved):
    if saved:
        with gzip.open(private(saved)) as f:
            bundle = json.load(f)
    else:
        bundle = predict(*rebuild(root))
    check(bundle)
    return bundle


def value_fallback(rows, root):
    source = root / "tariff-test/v1/baci.zip"
    with source.open("rb") as f:
        expected = read(HERE / "target-inputs.json")["documents"]["baci.zip"]["sha256"]
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError("BACI changed")
    with ZipFile(source) as z:
        a, b = annual(z, 2017), annual(z, 2018)
    updated = []
    for r in rows:
        if r["change"][-2]:
            x, y = a[r["hs"]].outside, b[r["hs"]].outside
            p = r["p"] + 0.7 * ((1 + x) / (2 + x + y) - 0.5) / 3
            change = r["change"].copy()
            change[-3] = float(np.log1p(y) - np.log1p(x))
            r = dict(r, p=p, change=change)
        updated.append(r)
    return menu(updated)


def alternate_signal(index, terms, prior, *, hidden=False, low_success=0.0):
    """Hidden priority averages the attempt incentive, not Beijing's logits.

    With imperfect verification, r is the ratio of the low and high signal
    rates when attempt costs are interior. Check both best responses directly.
    """
    p = prior[:, None]
    r = 0.1 * (low_success / SUCCESS) ** 2
    mass = p + r * (1 - p)
    base = index[:, None, :] + PRIORITY[None, :, None]

    def action(belief):
        probs = np.exp(log_probs(base + terms.offset(belief)))
        return probs, (probs[:, :, 1:] * terms.load[:, None, :]).sum(axis=2)

    certificate, certified_load = action(p / mass)

    def gain(t):
        silent, burden = action(p * (1 - t) / (1 - mass * t))
        delta = burden - certified_load
        return silent, delta.mean(axis=1, keepdims=True) if hidden else delta

    lo = np.zeros_like(p if hidden else base[:, :, 0])
    hi = np.full_like(lo, SUCCESS)
    for _ in range(44):
        mid = (lo + hi) / 2
        down = mid >= SUCCESS**2 * gain(mid)[1] / ATTEMPT
        lo, hi = np.where(down, lo, mid), np.where(down, mid, hi)
    t = (lo + hi) / 2
    silent, delta = gain(t)
    residual = max(
        float(abs(chance - s * np.clip(s * h * delta / ATTEMPT, 0, 1)).max())
        for chance, s, h in ((t, SUCCESS, 1), (t * r, low_success, 0.1))
    )
    if not residual < 1e-12:
        raise ValueError("Inconsistent private reports")
    observed = (mass * t)[..., None]
    probs = observed * certificate + (1 - observed) * silent
    cost = (probs[:, :, 1:] * terms.loss[:, None, :]).sum(axis=2)
    return probs, cost, residual


def report_stress(data, index, **options):
    def solve(mask, u, frozen=None):
        terms = continuation(Game(), data.vulnerability[mask], u, frozen=frozen)
        return alternate_signal(index[mask], terms, data.prior[mask], **options)

    p, c, error = solve(slice(None), data.pressure)
    delayed = data.pressure == 0.5
    table = np.empty((int(delayed.sum()), 2, 2, 3))
    for j, frozen in enumerate((None, 0.5)):
        for k, u in enumerate((0, 0.5, 1)):
            q, table[:, :, j, k], e = solve(delayed, u, frozen)
            error = max(error, e)
            if k == 1 and (
                not np.array_equal(table[:, :, j, k], c[delayed])
                or not np.array_equal(q, p[delayed])
            ):
                raise ValueError("Different at observed pressure")
    return p.mean(axis=1), table, error


def twins(data, y, *, presence=False):
    """Matched family and strategic fits, with identical features and folds."""
    indices = np.zeros((len(y), 2, 2))
    gradients = []
    for train, test in splits(data, "sector"):
        x = design(data.x, train)
        terms = continuation(Game(), data.vulnerability[train], data.pressure[train])
        for j, offset in enumerate((0, terms.offset(data.prior[train]))):
            beta, norm = fit(x[train], y[train], data.family[train], offset, shared=not presence)
            indices[test, j] = x[test] @ beta
            gradients.append(norm)
            if presence:
                break
    if presence:
        return np.exp(log_probs(indices[:, 0])), max(gradients)
    control = np.exp(log_probs(indices[:, 0, None, :] + PRIORITY[None, :, None])).mean(axis=1)
    strategic = response(
        indices[:, 1],
        continuation(Game(), data.vulnerability, data.pressure),
        data.prior,
        data.first,
    )
    costs, error = paths(data, {"game": indices[:, 1]}, "game", strategic)
    return control, strategic.probabilities.mean(axis=1), costs, max(gradients), error


def extend(bundle, root):
    rows, y = bundle["rows"], np.array(bundle["labels"])
    data = menu(rows)
    index = np.array(bundle["indices"]["sector"]["game"])
    wide = play(data, {"game": index}, "broad", slice(None), data.pressure)
    t = wide.success_high.mean(axis=1)
    scores = {
        k: np.rint(SCALE * v).astype(np.int64).tolist()
        for k, v in (
            ("p", data.prior),
            ("t", t),
            ("pt", data.prior * t),
            ("value", np.array([r["x"][0] for r in rows])),
        )
    }
    scores["trade"] = [r["trade"] for r in rows]
    scores["lines"] = [sum(r["history"][:2] if r["first"] else r["history"][2:]) for r in rows]

    reverse = np.array([r["reverse"] for r in rows], dtype=float)
    binary = data.history > 0
    rules = np.column_stack(
        (data.x, binary, np.nan_to_num(reverse), reverse >= 0.75, np.isnan(reverse))
    )
    presence = np.column_stack((data.history, binary))
    forecasts, costs, diagnostics = {}, {}, {}
    baseline, norm = twins(replace(data, x=presence), y, presence=True)
    forecasts["presence"] = baseline.tolist()
    diagnostics["presence"] = {"fits": 5, "gradient": norm}
    for name, spec in (("rules", replace(data, x=rules)), ("value", value_fallback(rows, root))):
        family, game, c, norm, error = twins(spec, y)
        forecasts[name + "_family"], forecasts[name + "_game"] = family.tolist(), game.tolist()
        costs[name] = c.tolist()
        diagnostics[name] = {"fits": 10, "gradient": norm, "residual": error}
    for name, opts in (("hidden", {"hidden": True}), ("imperfect", {"low_success": 0.35})):
        probs, c, error = report_stress(data, index, **opts)
        forecasts[name] = probs.tolist()
        costs[name] = c.tolist()
        diagnostics[name] = {"residual": error}
    return {"exclusion": scores, "forecast": forecasts, "costs": costs, "diagnostics": diagnostics}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", required=True, type=Path)
    cli.add_argument("--saved", type=Path)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    predictions = extend(primary(args.root, args.saved), args.root)
    seal = commitment(predictions)
    if SECOND.exists() and read(SECOND) != seal:
        raise ValueError("Challenge lock changed")
    if args.save:
        parent = private(args.save).parent
        parent.mkdir(parents=True, exist_ok=True)
        with (parent / "challenge.json.gz").open("xb") as f:
            f.write(gzip.compress(encode(predictions), compresslevel=1, mtime=0))
        with (parent / SECOND.name).open("x") as f:
            f.write(json.dumps(seal, indent=2) + "\n")
    print(len(predictions["exclusion"]["pt"]), "scores", seal["hashes"])
