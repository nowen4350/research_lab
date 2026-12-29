"""Freeze all seller probabilities without reading linked future objections."""

import argparse
import hashlib
import json
from pathlib import Path

from objection_archive import LOCAL, SELLERS, private
from objection_game import MODELS, data, solve
from objection_history import NAMES, window
from objection_inputs import (
    CORE,
    HERE,
    checked,
    digest,
    filename,
    old_book,
    portal_book,
    sha,
    write_json,
)

LOCK = HERE / "objection-predictions.json"
DEV = {
    "requests": "d62ae682518312825c31f00398b331a1febc436e312c9f6312bda7085f6df264",
    "links": "a5d0e9a9143af14071f45d2295ca8f58d686b4539a1a91e134c43f79397c1b55",
    "portal": "abaa80ca0ad94a2e704b636143f7e41305ca34c1e1502c94e368acad4ad1f0a6",
}
CODE = (
    "objection-protocol.md",
    "objection_archive.py",
    "objection_inputs.py",
    "objection_history.py",
    "objection_game.py",
    "objection_lock.py",
)


def fp(a):
    """Commit shapes and binary64 entries on the pinned single-threaded stack."""
    import numpy as np

    raw = np.ascontiguousarray(a, dtype="<f8")
    return hashlib.sha256(repr(raw.shape).encode("ascii") + raw.tobytes()).hexdigest()


def signatures():
    return {
        "core": CORE,
        "code_sha256": {file: sha(HERE / file) for file in CODE},
        "development": DEV,
        "sellers": list(SELLERS),
        "models": list(MODELS),
        "definition": "Row-major little-endian f64 with ASCII Python shape tuple prefix",
    }


def verify(root, work):
    for name in CORE:
        checked(root, name)
    for key, expected in DEV.items():
        if sha(filename(work, key)) != expected:
            raise ValueError(f"Regenerate development projection for {key}")


def frame(risk):
    n = len(risk.labels)
    order = [[r.doc, r.day.isoformat()] for r in risk.rows]
    return {
        "training": n,
        "future": len(order) - n,
        "training_events": risk.labels.sum(axis=0).astype(int).tolist(),
        "training_y": fp(risk.labels),
        "order": digest(order),
        "features": fp(risk.x),
        "loads": fp(risk.loads),
        "depth": fp(risk.count),
    }


def fit(risk):
    predictions, params, stats = {}, {}, {}
    for model in ("rich", *[m for m in MODELS if m != "rich"]):
        start = params.get("rich") if model != "scale" else None
        p, beta, checks = solve(risk, model, start)
        predictions[model], params[model] = p, beta
        stats[model] = list(checks)
        print(model, "iterations, max gradient, residual", checks, flush=True)
    return predictions, params, stats


def lock_arrays(risk, predictions, params, stats):
    n = len(risk.labels)
    return {
        **frame(risk),
        "parameters": {model: fp(params[model]) for model in MODELS},
        "diagnostics": stats,
        "fit": {k: fp(predictions[k][:n]) for k in MODELS},
        "held": {k: fp(predictions[k][n:]) for k in MODELS},
    }


def save(work, name, forecasts, params):
    import numpy as np

    arrays = {**forecasts, **{"beta_" + k: v for k, v in params.items()}}
    np.savez_compressed(private(work / f"probabilities-{name}.npz"), **arrays)


def read(work, name, risk, target):
    import numpy as np

    with np.load(work / f"probabilities-{name}.npz", allow_pickle=False) as archive:
        forecasts = {k: archive[k] for k in MODELS}
        params = {k: archive["beta_" + k] for k in MODELS}
    actual = lock_arrays(risk, forecasts, params, target["diagnostics"])
    if actual != target:
        raise ValueError("Prediction lock mismatch")
    return forecasts


def programs(work):
    book = old_book(work)
    for name in NAMES:
        if name == "portal":
            book = portal_book(work)
        yield name, book


def create(root, work):
    verify(root, work)
    lock = signatures()
    for name, book in programs(work):
        risk = data(book, name)
        print(name, window(name), len(risk.labels), len(risk.rows), flush=True)
        predictions, params, stats = fit(risk)
        save(work, name, predictions, params)
        lock[name] = lock_arrays(risk, predictions, params, stats)
        del risk
    return lock


def require(work):
    locked = json.loads(LOCK.read_text())
    if any(locked[k] != v for k, v in signatures().items()):
        raise ValueError("Changed forecast code or specifications")
    if locked != json.loads((work / LOCK.name).read_text()):
        raise ValueError("Unverified local prediction lock")
    return locked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=LOCAL / "development")
    args = parser.parse_args()
    work = private(args.work)
    lock = create(args.root, work)
    write_json(work / LOCK.name, lock)
    if LOCK.is_file():
        require(work)
    print(LOCK.name, sha(work / LOCK.name))


if __name__ == "__main__":
    main()
