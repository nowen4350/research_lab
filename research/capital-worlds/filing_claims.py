"""Freeze predictions for a new outcome on the same held list.

Access to previous dispositions is unnecessary for predicting the statements.
The exploratory reverse regression uses training decisions only and seals
conditional grant forecasts for both possible statements.
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from filing_forms import TARGETS, read_forms, selection, source
from filing_game import Z, binary_fit
from filing_inputs import HERE, prepare, sha
from filing_lock import DOCUMENT, PRODUCT, digest, document_lock, dump, product_lock, require
from filing_posts import histories, requests
from filing_predict import Scale, conditional, fit, history_matrix
from scipy.special import expit

LOCK = HERE / "filing-claims-lock.json"
CODE = (
    "filing-claims-protocol.md",
    "filing-claims-challenge.md",
    "filing_download.py",
    "filing_forms.py",
    "filing_claims.py",
)


@dataclass
class Claims:
    raw: dict
    forecasts: dict
    response: dict
    fitted: dict
    split: int


def logistic(x, train, y, *, positive=False):
    if len(y) == 0 or len(y) != len(train) or not 0 < y.sum() < len(y):
        raise ValueError("Training answers cannot support a binary fit")
    beta, info = binary_fit(x[train], y)
    if positive and beta[-1] < 0:
        beta, info = binary_fit(x[train, :-1], y)
        beta = np.append(beta, 0.0)
    return expit(x @ beta), {"beta": beta, "gradient": info["max_gradient"]}


def evidence(plan, train, held, answers):
    if (
        [r.post.doc for r in train] != [a.doc for a in answers]
        or any(not r.initial for r in train + held)
        or any(r.post.status is not None for r in held)
    ):
        raise ValueError("Require the prespecified sample and blind test records")
    take = np.array([i for i, v in enumerate(answers) if v.status == "linked"], dtype=int)
    selected = train + held
    pos = plan.positions(selected)
    law = plan.states["game"]
    weights = law.weight[pos]
    rates = law.rate[pos]
    raw = {
        "prior": weights @ Z,
        "arrival": ((weights * rates) @ Z) / (weights * rates).sum(axis=1),
        "updated": np.concatenate([conditional(plan, rows)["high_post"] for rows in (train, held)]),
    }
    history = plan.scalers["both"].apply(history_matrix(selected, "both"))
    full = np.column_stack((plan.features[pos], history))
    matrices = {
        "rate": full[:, :1],
        "scale": full[:, :2],
        "control": full,
    }
    for name, signal in raw.items():
        signal = signal[:, None]
        column = Scale.learn(signal[take]).apply(signal)
        matrices[name] = np.column_stack((full[:, :1], column))
        if name == "updated":
            matrices["augmented"] = np.column_stack((full, column))
    forecasts = {}
    fitted = {}
    for target in TARGETS:
        result = {}
        y = np.array([answers[i].outcome(target) for i in take])
        for name, x in matrices.items():
            positive = (name in raw and x.shape[1] > 1) or (
                name == "augmented" and x.shape[1] > full.shape[1]
            )
            result[name], fitted[target + "/" + name] = logistic(x, take, y, positive=positive)
            if name in raw or name == "augmented":
                label = name + "_free"
                result[label], fitted[target + "/" + label] = logistic(x, take, y)
        forecasts[target] = result
    # Exploratory. Status totals were known before the application study.
    y = np.array([train[i].post.label for i in take])
    response = {}
    response["control"], fitted["control"] = logistic(full, take, y)
    claimed = np.array([answers[i].outcome("neither") for i in take])
    x = np.column_stack((full[take], claimed))
    beta, diagnostics = binary_fit(x, y)
    fitted["claim"] = {"beta": beta, "gradient": diagnostics["max_gradient"]}
    for claim in (0, 1):
        response[str(claim)] = expit(full @ beta[:-1] + claim * beta[-1])
    return Claims(raw, forecasts, response, fitted, len(train))


def recipe():
    return digest({key: sha(HERE / key) for key in CODE})


def claim_lock(plan, training, held, answers):
    result = evidence(plan, training, held, answers)
    record = {
        "definition": "Prior statuses scored. New held US and third-country answers unopened.",
        "documents": digest(json.loads(DOCUMENT.read_text())),
        "recipe": recipe(),
        "development_bundle": sha(source(1)),
        "development_answers": digest(answers),
        "selected": [len(training), len(held)],
        "held_inputs": digest(held),
        "conditional_approval": digest(result.response),
        "all": digest(result),
        "forecasts": {k: digest(v) for k, v in result.forecasts.items()},
    }
    return result, record


def generate(root, training, blind, plan):
    train = selection(root, 1, training)
    held = selection(root, 2, blind)
    answers = read_forms(root, 1, train)
    result, record = claim_lock(plan, train, held, answers)
    return result, record, train, held, answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    args = parser.parse_args()
    root = args.root
    menus, checks = prepare(root)
    records = requests(root, 1, decisions=True)
    train = histories(records, menus[1], 1)
    plan = fit(menus, train)
    first = product_lock(menus, checks, records, plan)
    require(PRODUCT, first)
    posts = requests(root, 2, decisions=False)
    blind = histories(posts, menus[2], 2)
    require(DOCUMENT, document_lock(first, posts, blind, conditional(plan, blind)))
    print(dump(generate(root, train, blind, plan)[1]))


if __name__ == "__main__":
    main()
