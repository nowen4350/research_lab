"""Local orders in the 180-day goods network. See order-agents.md for the experiment."""

import argparse
import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from figaro import DEMAND, read
from stop180_inputs import BRIDGE, GOODS, HORIZON, materials, survey
from stop180_network import Case, Production, batch, ratio

HERE = Path(__file__).resolve().parent
RESULT = HERE / "order-agents.json"
CARS = GOODS.index("C29")
ELECTRONICS = GOODS.index("C26")


def allocate(p, requests, capacity):
    """Simultaneous proportional rationing. Requests are multiples of incumbent routes."""
    order = (p.incumbents @ requests[..., None])[..., 0]
    book = np.zeros_like(capacity)
    np.add.at(book, p.i, order)
    rate = np.minimum(1, ratio(capacity, book))
    used = book * rate
    delivered = p.receipts(rate, rate) * requests
    if np.max(used - capacity) > 1e-6 or not np.isclose(
        used.sum(), delivered.sum(), rtol=1e-10, atol=1e-6
    ):
        raise ArithmeticError("Unbalanced replacement orders")
    return delivered, used


def clear(p, capacity, due, early, protect):
    if not protect:
        return allocate(p, due + early, capacity)
    regular, used = allocate(p, due, capacity)
    advance, extra = allocate(p, early, np.maximum(0, capacity - used))
    return regular + advance, used + extra


def inputs(root):
    source = root / "stop180/raw"
    ratings, foreign, _ = survey(source / "criticality.zip")
    rows = materials(source / "2024-AIES31BASIC01.zip", 2024)
    domestic = foreign[: len(GOODS) - len(BRIDGE)] + [r["cover_days"] for r in rows.values()]
    return ratings, domestic, foreign


@dataclass
class History:
    factory: np.ndarray
    household: np.ndarray
    investment: np.ndarray
    requested: np.ndarray
    filled: np.ndarray
    advances: np.ndarray


def run(
    p,
    net,
    group,
    *,
    protect=False,
    periods=24,
    trigger=0.95,
    contract=False,
    always=False,
    current_only=False,
):
    """Request a single next installment after a short fill. Replenish through the same book."""
    case = p.case
    step = case.step
    if (
        case.policy != "proportional"
        or case.scope != "world"
        or step != 15
        or case.match != "lines"
        or not 0 < case.replace <= 1
        or not 0 < trigger <= 1
        or periods < 1
    ):
        raise ValueError("Unsupported ordering experiment")
    focal = (p.j[:, None] == CARS) & (np.arange(p.c) == p.us)
    allowed = {"fixed": np.zeros_like(p.active), "car": focal, "others": ~focal, "all": p.active}[
        group
    ]
    # All flows use common annual basic-price units. Only ratios enter inventory updates.
    unit = p.request * p.incumbents.sum(axis=1)
    live = (unit > 0) & allowed
    balance = np.zeros_like(unit)
    short = np.zeros_like(live)
    output = np.ones_like(p.orders)
    china = p.days[p.j] * p.share
    other = p.days[p.j] * (1 - p.share)
    final = net.final[:, : p.n, p.us, DEMAND.index("P3_S14")].T
    capital = net.final[:, : p.n, p.us, DEMAND.index("P51G")].T
    timeline = []
    for tick in range(periods):
        day = step * tick
        before = output
        diverted = np.zeros_like(p.final)
        moved = np.zeros_like(unit)
        early = np.zeros_like(unit)
        bids = 0.0
        if day >= max(case.qualification, case.transit):
            due = np.maximum(0, 1 - balance)
            early = (live & (always | short) & (tick + 1 < periods)).astype(float)
            bids = (unit * (due + early)).sum()
            # Each agent observes its aggregate fill for that input, never a rival's book.
            limit = case.divert * before * p.final
            if contract:
                limit = np.minimum(limit, p.book)
            moved, diverted = clear(p, limit, due * p.request, early * p.request, protect)
            filled = ratio(moved, unit)
            if np.max(filled - due - early) > 1e-7 or np.max(diverted - limit) > 1e-6:
                raise ArithmeticError("Unrequested or unearned shipment")
            short = filled + 1e-9 < trigger * (due if current_only else due + early)
            # Advance receipts cancel next period's nominal claims. Missed orders expire.
            balance = np.maximum(0, balance + filled - 1)
        china += step * ((p.share if day < case.transit else 0) + ratio(moved, p.scale))
        other += step * ratio(p.receipts(before, before), p.scale)
        output, china, other, _ = batch(china, other, p.share, p.j, p.active, step, case.match, p.n)
        # Current final deliveries draw from previous output. Diverted goods leave final buyers
        # proportionally across destinations, including foreign buyers.
        rate = before - ratio(diverted, p.final)
        if day >= case.transit:
            rate[:, p.cn] = 0
        if rate.min() < -1e-8 or output.max() > 1 + 1e-8 or min(china.min(), other.min()) < -1e-7:
            raise ArithmeticError("Invalid inventory or shipment")
        served = ratio((final * rate).sum(axis=1), final.sum(axis=1))
        investment = ratio((capital * rate).sum(axis=1), capital.sum(axis=1))
        timeline.append(
            (output[:, p.us], served, investment, bids, moved.sum(), np.count_nonzero(early))
        )
    if balance.max() > 1e-7:
        raise ArithmeticError("Unsettled forward orders")
    return History(*map(np.array, zip(*timeline, strict=True)))


def window(h, base, start):
    t = slice(start, start + 12)

    def thousandths(series):
        return round(15_000 * float(series[t].sum()))

    def change(current, prior):
        return round(10_000 * (float(current[t].sum() / prior[t].sum()) - 1))

    return {
        "vehicle_millidays": thousandths(h.factory[:, CARS]),
        "household_electronics_millidays": thousandths(h.household[:, ELECTRONICS]),
        "investment_electronics_millidays": thousandths(h.investment[:, ELECTRONICS]),
        "requested_change_bp": change(h.requested, base.requested),
        "filled_change_bp": change(h.filled, base.filled),
        "early_orders": int(h.advances[t].sum()),
    }


def compare(p, net, *, trigger=0.95, periods=24, current_only=False):
    base = run(p, net, "fixed", periods=periods)
    np.testing.assert_allclose(
        base.factory[: HORIZON // p.case.step], p.run()[0], rtol=0, atol=1e-9
    )
    result = {"fixed": [window(base, base, i) for i in range(0, periods, 12)]}
    for contract in (False, True):
        cases = {}
        for name, group in (
            ("car", "car"),
            ("others", "others"),
            ("all", "all"),
            ("due_first", "all"),
            ("automatic", "all"),
        ):
            h = run(
                p,
                net,
                group,
                contract=contract,
                protect=name == "due_first",
                always=name == "automatic",
                trigger=trigger,
                current_only=current_only,
                periods=periods,
            )
            if contract and name == "due_first":
                for key in ("factory", "household", "investment", "filled"):
                    np.testing.assert_allclose(
                        getattr(h, key), getattr(base, key), rtol=1e-10, atol=1e-9
                    )
            cases[name] = [window(h, base, i) for i in range(0, periods, 12)]
        result["book" if contract else "flex"] = cases
    return result


def panel(net, raw, year):
    main = Case(replace=0.8, qualification=30)
    p = Production(net, *raw, main)
    report = {"reference": compare(p, net)}
    if year == 2024:
        rows, areas = np.nonzero(p.request > 0)
        report["buyers"] = len(set(zip(p.j[rows].tolist(), areas.tolist(), strict=True)))
        report["inputs"] = len(rows)
        report["current_only"] = compare(p, net, current_only=True)
        report["tighter_signal"] = compare(p, net, trigger=0.8)
        report["one_window"] = compare(p, net, periods=12)
        for label, changes in {
            "tight": {"divert": 0.02},
            "loose": {"divert": 0.25},
            "late": {"replace": 0.5, "qualification": 60},
            "low_stock": {"cover": 0.5, "foreign_cover": 0.5},
            "omit_small": {"threshold": 0.001},
            "more_critical": {"critical": "extended"},
        }.items():
            report[label] = compare(Production(net, *raw, replace(main, **changes)), net)
    return report


def check_sources(root):
    from data.evidence import anchors, archived
    from data.evidence import read as ledger

    docs = ledger(HERE / "order-readings.json")["documents"]
    if set(docs) != {"bray", "quake", "pichler", "aggregation"}:
        raise ValueError("Incomplete literature archive")
    for k, v in docs.items():
        anchors(archived(root / "order-agents/v1/evidence", k, v), v)
    print(
        "Verified",
        len(docs),
        "readings and",
        sum(len(v["checks"]) for v in docs.values()),
        "passages",
        flush=True,
    )


def build(root):
    check_sources(root)
    raw = inputs(root)
    out = {}
    for year, net in read(root / "trade-stop/v1/io.tsv.gz", [2022, 2023, 2024]):
        if net.audit()["balance_error_max_million"] or str(year) in out:
            raise ValueError("Check historical accounts")
        out[str(year)] = panel(net, raw, year)
        print("Tested", year, flush=True)
    if set(out) != {"2022", "2023", "2024"}:
        raise ValueError("Missing year")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    rebuilt = build(args.root)
    if args.save:
        with args.save.open("x") as f:
            f.write(json.dumps(rebuilt, indent=2) + "\n")
    elif rebuilt != json.loads(RESULT.read_text()):
        raise ValueError("Order experiment changed")
