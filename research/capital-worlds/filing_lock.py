"""Two locks. The first needs no List 2 requests and the second no dispositions.

Hashes include unrounded floating point predictions ordered by code or by
posting day and numeric docket suffix. No row-level records are written here.
"""

import argparse
import hashlib
import json
from dataclasses import asdict, is_dataclass, replace
from datetime import date
from pathlib import Path

from filing_inputs import HERE, inventory, prepare, sha
from filing_posts import histories, requests

PRODUCT = HERE / "filing-product-lock.json"
DOCUMENT = HERE / "filing-document-lock.json"
SOURCES = (
    "filing-protocol.md",
    "filing-inputs.json",
    "filing_inputs.py",
    "filing_posts.py",
    "filing_game.py",
    "filing_predict.py",
    "filing_lock.py",
    "../reallocation/trade_tape.py",
)


def scalar(value):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, date):
        return value.isoformat()
    if hasattr(value, "tolist"):
        return value.tolist()
    raise TypeError(type(value))


def digest(value):
    data = json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False, default=scalar
    ).encode()
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False, default=scalar)


def require(path, value):
    if path.read_text() != dump(value) + "\n":
        raise ValueError(f"Lock mismatch: {path.name}")


def sources():
    return digest({k: sha(HERE / k) for k in SOURCES})


def product_lock(menus, checks, records, plan):
    return {
        "definition": "List 1 training only. No List 2 request rows.",
        "recipe": sources(),
        "inputs": digest(inventory()),
        "eligible": [len(menus[n]) for n in (1, 2)],
        "trade": digest([menus, checks]),
        "training": digest(records),
        "plan": digest(plan),
        "probabilities": {
            task: {"models": sorted(pred), "sha256": digest([plan.codes, pred])}
            for task, pred in plan.static.items()
        },
    }


def document_lock(first, posts, arrivals, probabilities):
    if any(row.status is not None for row in posts):
        raise ValueError("Disposition entered blind pass")
    return {
        "definition": "Apply the product lock to List 2 columns A to E. No status labels.",
        "product": digest(first),
        "request_fields": digest(posts),
        "histories": digest(arrivals),
        "models": sorted(probabilities),
        "probabilities": digest(probabilities),
    }


def check_recipe():
    first = json.loads(PRODUCT.read_text())
    second = json.loads(DOCUMENT.read_text())
    if (
        first["recipe"] != sources()
        or first["inputs"] != digest(inventory())
        or second["product"] != digest(first)
    ):
        raise ValueError("Prediction recipe changed")
    return first, second


def run(root, stage):
    """Compare each earlier digest before reading the next part of the workbook."""
    from filing_predict import conditional, fit

    menus, checks = prepare(root)
    records = requests(root, 1, decisions=True)
    training = histories(records, menus[1], 1)
    plan = fit(menus, training)
    first = product_lock(menus, checks, records, plan)
    if stage == "product":
        return first
    require(PRODUCT, first)
    unopened = requests(root, 2, decisions=False)
    blind = histories(unopened, menus[2], 2)
    probabilities = conditional(plan, blind)
    second = document_lock(first, unopened, blind, probabilities)
    if stage == "document":
        return second
    require(DOCUMENT, second)
    if stage == "verify":
        return {"verified": [digest(first), digest(second)]}
    if stage != "score":
        raise ValueError(stage)
    from filing_score import evaluate

    held = requests(root, 2, decisions=True)
    if [replace(row, status=None) for row in held] != unopened:
        raise ValueError("Status ledger shifted")
    return evaluate(root, menus, checks, {1: records, 2: held}, plan, probabilities)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("product", "document", "verify", "pins"))
    parser.add_argument("--root", type=Path, default=Path(".local"))
    args = parser.parse_args()
    print(dump({"files": inventory()} if args.stage == "pins" else run(args.root, args.stage)))


if __name__ == "__main__":
    main()
