"""Replay the sealed auction evidence and independently check the timing receipt."""

import argparse
import hashlib
import json
import logging
from itertools import product
from pathlib import Path

from sealed_market import (
    METHODS,
    SIZES,
    direct,
    enumerate_book,
    linear,
    maxsat,
    verify,
    workloads,
)

HERE = Path(__file__).parent
RESULT = HERE / "sealed-results.json"


def teaching_auction():
    """Takeuchi et al., pp. 8–9. Each customer can get at most one package.
    Bits of a mask are the months required. Search all 3^3 bid combinations.
    """
    menus = [[(7, 200), (1, 80)], [(1, 100), (3, 120)], [(6, 150), (4, 80)]]
    feasible = []
    for choices in product(*[[(0, 0), *menu] for menu in menus]):
        masks, values = zip(*choices, strict=True)
        if any(x & y for i, x in enumerate(masks) for y in masks[:i]):
            continue
        feasible.append((sum(values), values))
    top, row = max(feasible)
    other = [max(t for t, y in feasible if not y[i]) for i in range(3)]
    return dict(
        total=top,
        accepted=list(row),
        without=other,
        paid=[x + y - top for x, y in zip(row, other, strict=True)],
    )


def example(z):
    bids = [10] * 5 + [z]
    feasible, winners, total, without = enumerate_book(bids)
    out = direct(bids)
    verify(bids, out, brute=True)
    # Slot prices upper-bound all feasible bids via weak duality.
    prices = [0, 10, 0, 10, 0, 10, 0]
    if any(prices[i] + prices[i + 1] < b for i, b in enumerate(bids)) or sum(prices) != total:
        raise ValueError("Not a tight slot certificate")
    return dict(
        last=z,
        feasible=feasible,
        masks=winners,
        welfare=total,
        removed=without,
        paid=[max(0, x - 1) for x in out],
        sales=sum(x - 1 for x in out if x),
        added_conflict=enumerate_book(bids, [(0, 2)])[2],
    )


def distribution(samples, scale):
    if len(samples) != 7 or any(type(x) is not int or x <= 0 for x in samples):
        raise ValueError("Need seven positive timings")
    return [round(sorted(samples)[i] / scale, 6) for i in (0, 3, 6)]


def timings(rows):
    if set(rows) != set(METHODS):
        raise ValueError("Incomplete methods")
    summary = {}
    for method, row in rows.items():
        loops = row["loops"]
        if (
            type(loops) is not int
            or loops < 1
            or loops & (loops - 1)
            or row["warmup_ns"] < 5_000_000
        ):
            raise ValueError("Check warmup repeats")
        summary[method] = distribution(row["ns"], 8000 * loops)
    return summary


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def from_receipts(root):
    sample = json.loads((root / "run.json").read_text())
    second = json.loads((root / "clock.json").read_text())
    if set(second) != {"lp", "labels"} or set(sample["samples"]) != set(map(str, SIZES)):
        raise ValueError("Missing size or control")
    rows = {}
    for n, books in workloads().items():
        part = sample["samples"][str(n)]
        if (
            books != part["books"]
            or len(part["order"]) != 7
            or any(sorted(line) != sorted(METHODS) for line in part["order"])
        ):
            raise ValueError("Books or batch order changed")
        if set(part["outputs"]) != set(METHODS):
            raise ValueError("Missing control")
        for name, results in part["outputs"].items():
            for b, y in zip(books, results, strict=True):
                verify(b, y)
                if name in {"lean", "c", "python"} and y != direct(b):
                    raise ValueError("Native decision mismatch")
        rows[str(n)] = dict(
            winners=[sum(x != 0 for x in y) for y in part["outputs"]["lean"]],
            us=timings(part["times"]),
            raw=part["times"],
        )
    return dict(
        **{k: v for k, v in sample.items() if k != "samples"},
        results=rows,
        supplemental_us={
            k: {key: distribution([r[key] for r in xs], 8000) for key in ["inside_ns", "wall_ns"]}
            for k, xs in second.items()
        },
        files={k: digest(root / k) for k in ["run.json", "clock.json"]},
        example=[example(1), example(9)],
        published=teaching_auction(),
    )


def check(data):
    if data["example"] != [example(1), example(9)] or data["published"] != teaching_auction():
        raise ValueError("Changed examples")
    if (
        data["checked"] != 5461
        or len(data["core_check_ns"]) != 3
        or min(data["core_check_ns"]) <= 0
    ):
        raise ValueError("Missing correctness checks")
    for n, books in workloads().items():
        obs = data["results"][str(n)]
        if timings(obs["raw"]) != obs["us"]:
            raise ValueError("Timing summary mismatch")
        results = [direct(b) for b in books]
        for b, y in zip(books, results, strict=True):
            verify(b, y)
        if [sum(bool(x) for x in y) for y in results] != obs["winners"]:
            raise ValueError("Changed winner counts")
    print(
        "24 constructed auctions, 126 timing batches, two price profiles and one published example"
    )


def replay(root, data):
    from data.evidence import anchors, archived

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    if from_receipts(root) != data:
        raise ValueError("Timing or output evidence changed")
    docs = json.loads((HERE / "sealed-readings.json").read_text())["documents"]
    if set(docs) != {"nees", "ucsd", "vcg", "path", "formal", "prices", "messages", "replacement"}:
        raise ValueError("Missing source")
    for k, record in docs.items():
        anchors(archived(root, k, record), record, compact=True)
    hits = 0
    for n, books in workloads().items():
        for solve in (linear(n), linear(n, True), maxsat(n)):
            for b in books:
                verify(b, solve(b))
                hits += 1
    print(
        len(docs),
        "source PDFs,",
        sum(len(b["checks"]) for b in docs.values()),
        "passages, 144 saved schedules,",
        hits,
        "fresh LP or RC2 settlements",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path)
    args = parser.parse_args()
    data = json.loads(RESULT.read_text())
    check(data)
    if args.sources:
        replay(args.sources, data)
