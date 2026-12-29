"""Commit a joint statement law on the unopened remainder of List 1.

The sample is conditional on previous attempts. Its dispositions are already
public. No List 1 disposition enters the estimation of the reverse transfer.
"""

import argparse
import json
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from filing_download import pack, pilot, private, public_id, retrieve
from filing_forms import TARGETS, read_forms, selection, source
from filing_inputs import HERE, LOCAL, prepare, sha
from filing_lock import digest, dump, require
from filing_posts import calendar, earlier, histories, requests, training_counts
from filing_replication import LOCK as PRIOR
from filing_replication import frame, lock

LOCK = HERE / "filing-pool-lock.json"
CONCENTRATION = (1.0, 0.25, 4.0)
FILES = (
    "filing-pool-protocol.md",
    "filing_pool.py",
    "filing_private.py",
    "filing_applicants.py",
    "filing_inputs.py",
    "filing_posts.py",
    "filing_game.py",
    "filing_predict.py",
    "filing_claims.py",
    "filing_forms.py",
    "filing_download.py",
    "filing_replication.py",
    "filing_lock.py",
    "filing-replication-lock.json",
    "filing-inputs.json",
    "../reallocation/trade_tape.py",
)


def recipe():
    return digest({k: sha(HERE / k) for k in FILES})


def blind(row):
    return replace(row, post=replace(row.post, status=None))


def remainder(rows, initial, extra, example):
    seen = {a.post.doc for a in initial + extra}
    chosen = sorted(
        [
            blind(a)
            for a in rows
            if a.initial and a.post.doc not in seen and public_id(1, a.post) != example
        ],
        key=lambda a: a.post.doc,
    )
    if not chosen or len({a.post.pair for a in chosen}) != len(chosen):
        raise ValueError("Bad remaining frame")
    return chosen


def earlier_answers(first, answers, held, base):
    """The only content history is the original sampled List 1 postings."""
    if [r.post.doc for r in first] != [a.doc for a in answers]:
        raise ValueError("History does not match the attempt list")
    visible = [
        (r.post, a.outcome("neither"))
        for r, a in zip(first, answers, strict=True)
        if a.status == "linked"
    ]
    out = {}
    for name in ("name", "code"):
        counts = []
        prob = []
        for r in held:
            values = [
                x
                for p, x in visible
                if p.day < r.post.day and getattr(p, name) == getattr(r.post, name)
            ]
            prob.append((base + sum(values)) / (1 + len(values)))
            counts.append(len(values))
        out[name] = (counts, prob)
    return out


def arrive(law, high, pos, rows, lags):
    """Update activity and difficulty given a first name on the product."""
    import numpy as np

    elapsed = np.array([earlier(lags, r.lag) for r in rows])
    k = np.array([r.rivals for r in rows])
    posterior = law.posterior(pos, elapsed, k, arrival=True)
    return ((posterior * high[pos]).sum(axis=1), (posterior * law.success[pos]).sum(axis=1))


def reverse(menus, train, sample, answers, held):
    """All fit inputs are from List 2. List 1 first postings are status blind."""
    import numpy as np
    from filing_claims import logistic
    from filing_game import REGIMES, Z, build, estimate
    from filing_predict import Scale, design, history_matrix
    from filing_private import build as private_build
    from filing_private import fit_private

    if (
        not held
        or any(r.post.status is not None for r in held)
        or [r.post.doc for r in sample] != [a.doc for a in answers]
        or not all(r.initial for r in sample + held)
    ):
        raise ValueError("Bad reverse transfer")
    all_codes = menus[2] + menus[1]
    split = len(menus[2])
    p = np.array([m.prior for m in all_codes])
    x = design(all_codes, split, "full")
    k, g = map(np.array, training_counts(menus[2], train))
    b, common_runs = estimate(x[:split], p[:split], k, g, REGIMES["game"])
    c, private_runs = fit_private(x[:split], p[:split], k, g)
    common, _ = build(x, p, b, REGIMES["game"])
    individual, data = private_build(x, p, c)
    if individual.error > 1e-12 or np.any(np.abs(data[-2]) >= 40) or np.any(np.abs(data[-1]) >= 27):
        raise ValueError("Heterogeneous extrapolation error")
    index = {m.code: i for i, m in enumerate(all_codes)}
    all_rows = sample + held
    pos = np.array([index[r.post.code] for r in all_rows])
    if np.any(pos[: len(sample)] >= split) or np.any(pos[len(sample) :] < split):
        raise ValueError("Overlapping markets")
    lags = calendar(train)
    common_high = arrive(common, np.broadcast_to(Z, common.rate.shape), pos, all_rows, lags)[0]
    heterogeneous = arrive(individual.states, individual.high, pos, all_rows, lags)[0]
    fit = {
        "parameters": (b, c),
        "common": common_runs,
        "private": private_runs,
        "residual": individual.error,
        "calibration": {},
    }
    take = np.array([i for i, a in enumerate(answers) if a.status == "linked"], dtype=int)
    y = np.array([answers[i].outcome("neither") for i in take])
    start = len(sample)
    history = history_matrix(all_rows, "both")
    scale = Scale.learn(history_matrix([r for r in train if r.initial], "both"))
    full = np.column_stack((x[pos], scale.apply(history)))
    pred = {}
    for key, values in (("rate", full[:, :1]), ("scale", full[:, :2]), ("control", full)):
        prob, detail = logistic(values, take, y)
        fit["calibration"][key] = detail
        pred[key] = prob[start:]
    for key, v in (("common", common_high), ("private", heterogeneous)):
        pred[key + "_literal"] = v[start:]
        pred[key + "_proof"] = 0.7 * v[start:]
        feature = v[:, None]
        design_signal = np.column_stack((full[:, :1], Scale.learn(feature[take]).apply(feature)))
        for label, constrained in ((key, True), (key + "_free", False)):
            prob, detail = logistic(
                design_signal, take, y, positive=constrained and design_signal.shape[1] > 1
            )
            pred[label] = prob[start:]
            fit["calibration"][label] = detail
    return pred, fit


@dataclass
class Predictions:
    selected: list
    rates: dict
    groups: dict
    history: dict
    probabilities: dict
    fit: dict


def forecast(menus, rows, samples, answers, extra, example):
    from filing_applicants import alias

    selected = remainder(rows[1], samples[1], extra, example)
    if len(selected) != 886:
        raise ValueError("Unexpected size for last application test")
    usable = [r for r in answers[1] if r.status == "linked"]
    rates = {t: sum(a.outcome(t) for a in usable) / len(usable) for t in TARGETS}
    if rates["neither"] != 188 / 297:
        raise ValueError("Wrong rate on first development sample")
    groups = {
        "name": [r.post.name for r in selected],
        "code": [r.post.code for r in selected],
        "alias": [alias(r.post.name) for r in selected],
    }
    history = earlier_answers(samples[1], answers[1], selected, rates["neither"])
    probabilities, fit = reverse(menus, rows[2], samples[2], answers[2], selected)
    plan = Predictions(selected, rates, groups, history, probabilities, fit)
    record = {
        "definition": "Unopened List 1 statements after selection. Index statuses scored.",
        "recipe": recipe(),
        "development_archives": {str(i): sha(source(i)) for i in (1, 2)},
        "select": digest(selected),
        "n": len(selected),
        "counts": {key: dict(Counter(Counter(seq).values())) for key, seq in groups.items()},
        "joint": {
            "prior": rates,
            "concentration": CONCENTRATION,
            "partitions": digest(groups),
            "rule": "Product of exact assignment probabilities B(alpha+s,beta+n-s)/B(alpha,beta).",
        },
        "individual": digest([history, probabilities]),
        "training": digest([menus, rows[2], samples[2], answers]),
        "plan": digest(plan),
    }
    return plan, record


def generate(root):
    menus, _ = prepare(root)
    rows = {n: histories(requests(root, n, decisions=True), menus[n], n) for n in (1, 2)}
    frames = [frame(n, rows[n], pilot(root, n)) for n in (1, 2)]
    require(PRIOR, lock(frames))
    samples = {n: selection(root, n, rows[n]) for n in (1, 2)}
    answers = {n: read_forms(root, n, samples[n]) for n in (1, 2)}
    return forecast(menus, rows, samples, answers, frames[0].union, pilot(root, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    plan, seal = generate(args.root)
    if not args.download:
        print(dump(seal))
        return
    require(LOCK, seal)
    if not args.private:
        parser.error("Need a private path")
    folder = private(args.private / "remaining")
    dest = private(args.private / "remainder.tar.xz")
    if dest.exists():
        raise FileExistsError("Keep the sealed archive")
    records = retrieve(folder, [public_id(1, a.post) for a in plan.selected])
    if not any(r["status"] == "pdf" for r in records):
        raise ValueError("No PDF evidence")
    pack(folder, records, dest)
    print(
        json.dumps(
            {
                "path": str(LOCAL / dest.name),
                "bytes": dest.stat().st_size,
                "sha256": sha(dest),
                "documents": len(records),
            }
        )
    )


if __name__ == "__main__":
    main()
