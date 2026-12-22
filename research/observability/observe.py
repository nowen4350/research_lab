"""Two small observation graphs. Print ranked actions and posterior mass."""

import argparse
import json
from fractions import Fraction
from pathlib import Path

from observation_graph import Node, decide

BALANCE = "research/company-evidence/balance.py (synthetic)"
SHIP = "data/supply-chain/supply.json"


def industrial(price=Fraction(1, 10)):
    def root(lo, hi, cost=None):
        return Node((), lambda: dict.fromkeys(range(lo, hi + 1), 1), BALANCE, cost)

    return dict(
        output=root(0, 10),
        imports=root(0, 3, 0),
        domestic=root(0, 4, price),
        stock=root(-1, 1, price),
        other=root(0, 8, price),
        intensity=root(1, 2),
        exports=Node(
            ("output", "imports", "domestic", "stock"),
            lambda q, i, d, s: {q + i - d - s: 1},
            BALANCE,
            0,
        ),
        load=Node(("output", "other"), lambda q, b: {2 * q + b: 1}, BALANCE, price),
        emissions=Node(("load", "intensity"), lambda x, f: {x * f: 1}, BALANCE, price),
    )


def shipment():
    source = json.loads((Path(__file__).resolve().parents[2] / SHIP).read_text())
    rows = source["worlds"]

    def question(name):
        return Node(
            ("scenario",),
            lambda i: {rows[i]["answers"][name]: 1},
            SHIP,
            Fraction(str(source["costs"][name])),
        )

    nodes = {"scenario": Node((), lambda: {i: r["weight"] for i, r in enumerate(rows)}, SHIP)}
    nodes.update({name: question(name) for name in source["costs"]})
    return nodes, lambda i: rows[i]["utility"]


def sensors():
    """Two conditionally independent readings and one copy of the first."""

    def signal(truth):
        return {truth: 3, 1 - truth: 1}

    nodes = {
        "truth": Node((), lambda: {0: 1, 1: 1}, "symmetric synthetic prior"),
        "first": Node(("truth",), signal, "synthetic instrument A", Fraction(1, 20)),
        "copy": Node(("first",), lambda v: {v: 1}, "duplicate of A", Fraction(1, 20)),
        "second": Node(("truth",), signal, "synthetic instrument B", Fraction(1, 20)),
    }
    return nodes, lambda truth: {"zero": 1 - truth, "one": truth}


def run(model, evidence, budget, price):
    if model == "sensors":
        nodes, payoff = sensors()
        return decide(nodes, "truth", evidence, budget, payoff)
    if model == "shipment":
        nodes, payoff = shipment()
        return decide(nodes, "scenario", evidence, budget, payoff)
    if "imports" in evidence or "exports" in evidence:
        raise ValueError("trade is fixed in this example")

    def payoff(q):
        return {f"order {i}": -abs(q - i) for i in range(11)}

    nodes = industrial(price)
    return decide(nodes, "output", dict(exports=6, imports=1, **evidence), budget, payoff)


def report(result):
    return dict(
        states=result["states"],
        branches=[dict(b, probability=str(b["probability"])) for b in result["branches"]],
        posterior={str(k): str(v) for k, v in result["posterior"].items()},
        stop=result["stop"],
        utility=str(result["utility"]),
        choice=result["choice"],
        gain=str(result["gain"]),
        gains={k: str(v) for k, v in sorted(result["gains"].items(), key=lambda kv: -kv[1])},
    )


def examples():
    return {
        f"{model}-{budget}-{name}": report(run(model, evidence, budget, Fraction(1, 10)))
        for model, name, evidence in [
            ("industrial", "trade", {}),
            ("industrial", "emissions", {"emissions": 32}),
            ("sensors", "copy", {"first": 1, "copy": 1}),
            ("sensors", "independent", {"first": 1, "second": 1}),
            ("shipment", "start", {}),
            ("shipment", "stale", {"tracking": "stale"}),
        ]
        for budget in (1, 2)
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("industrial", "shipment", "sensors", "examples"))
    parser.add_argument("--budget", type=int, default=1)
    parser.add_argument("--price", type=Fraction, help="uniform industrial measurement cost")
    parser.add_argument("--evidence", type=json.loads, default={})
    args = parser.parse_args()
    if args.model == "examples" and (args.evidence or args.budget != 1):
        parser.error("examples uses fixed inputs")
    if args.price is not None and args.model != "industrial":
        parser.error("price only applies to industrial")
    if not isinstance(args.evidence, dict):
        parser.error("evidence must be a JSON object")
    try:
        result = (
            examples()
            if args.model == "examples"
            else report(
                run(
                    args.model,
                    args.evidence,
                    args.budget,
                    Fraction(1, 10) if args.price is None else args.price,
                )
            )
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
