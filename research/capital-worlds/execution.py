"""A location experiment with separate evidence for chip arrivals and robot service."""

import argparse
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from chip_records import HERE, RECEIPTS, audit

from data.evidence import read

OUT = HERE / "execution.json"


def covered(fleet, own, gross, per, allocation):
    if min(fleet, gross, per, own, allocation) < 0 or max(own, allocation) > 1:
        raise ValueError("Invalid service assumption")
    return min(fleet, own * fleet + per * allocation * gross)


def crossover(big, small, less, more, own):
    """Smaller fleet strictly leads only inside the open effort interval."""
    if not (big > small > 0 and more > less > 0 and 0 <= own <= 1):
        raise ValueError("Need opposing advantages and a common local fraction")
    low = Q(own * (big - small), more - less)
    high = Q(small - own * big, less)
    critical = Q(small * (more - less), big * more - small * less)
    if (low < high) != (own < critical):
        raise ValueError("Wrong service threshold")
    return low, high, critical


def failed(won0, calls0, won1, calls1, total, ceiling):
    """Worst ratios charge all missing work only to the cheaper policy."""
    if not 0 < won0 <= total or not 0 < won1 < total or min(calls0, calls1) <= 0 or ceiling < 0:
        raise ValueError("Invalid counts")
    old = Q(calls0, won0)
    new = Q(calls1, won1)
    worst = Q(calls1 + ceiling * (total - won1), won1)
    tie = (old * won1 - calls1) / (total - won1)
    return [old, new, old / new, worst, old / worst, 1 - worst / old, tie]


def needed(machines, load, width=8):
    if min(load, width) <= 0 or machines < 0:
        raise ValueError("Check slots")
    return width * ((machines + load - 1) // load)


def slot_test(result, chips, total):
    rows = []
    index = [result["policies"].index(k) for k in ("round-5", "rondo")]
    for pct, table in (
        (50, result["sensitivity"]["50"]),
        (60, result["outcome"]["primary"]["robust"]),
        (70, result["sensitivity"]["70"]),
    ):
        for mode in index:
            sizes = table[mode]
            if not (sizes[0] == sizes[2] and sizes[1] == sizes[3] == 0):
                raise ValueError("Revisit the paired loads")
            slots = sizes[0]
            rows.append(
                [
                    pct,
                    result["policies"][mode],
                    slots,
                    slots * (chips // 8),
                    slots * ((chips // 100) // 8),
                    needed(total, slots) if slots else None,
                ]
            )
    return rows


def rounded(items, n=6):
    return [round(float(x), n) for x in items]


def tenths(t):
    return [Q(j, 10) for j in t["tenths_H"]]


def evaluate(receipts, stocks, service):
    data = receipts["by_location"]
    one = Q(1, 100)
    dated = []
    for t in range(4):
        c, u = [stocks[id][t] for id in ("CN", "US")]
        cn, us = [data[code][f"{2022 + t} Q4"] for code in ("CN", "US")]
        cH, uH = tenths(cn), tenths(us)
        dated.append(
            [
                2022 + t,
                c,
                u,
                *rounded(
                    [
                        cH[1],
                        uH[1],
                        Q(c, u),
                        uH[1] / cH[1],
                        uH[1] * c / (u * cH[1]),
                        *(u / one / v for v in reversed(cH)),
                    ]
                ),
            ]
        )
    if cn["missing_chips"] != "0" or us["missing_chips"] != "0":
        raise ValueError("Nameplate incomplete in anchor year")
    sensitivity = []
    orders = {}
    for k in (Q(0), Q(1, 10), Q(4, 25)):
        for i, j in product(range(3), repeat=2):
            low, high, cut = crossover(c, u, cH[i], uH[j], k)
            sensitivity.append(
                [str(k), i, j, *rounded([low / one, high / one, cut], 9), low < high]
            )
        for q in (1, 3, 4, 10, 12, 20, 21, 115, 116):
            x = [covered(c, k, h, q, one) for h in cH]
            y = [covered(u, k, h, q, one) for h in uH]
            signs = ["CN" if a > b else "US" if a < b else "tie" for a, b in product(x, y)]
            orders[f"{k}|{q}"] = [
                *rounded(x + y, 4),
                signs[4],
                signs[0] if len(set(signs)) == 1 else "open",
                *rounded([x[1] - c * k, y[1] - u * k], 4),
            ]

    def middle(dc, du):
        return rounded([covered(c, Q(1, 10), cH[1], 4, dc), covered(u, Q(1, 10), uH[1], 4, du)])

    slots = slot_test(service, cn["groups"]["910C"][0] // 10, c)
    trials = [(63, 1088, 70, 359), (72, 1368, 73, 390)]
    missing = [[*row, 75, b, *rounded(failed(*row, 75, b))] for row in trials for b in (0, 30, 113)]
    first = cn["groups"]["Chinese_design"]
    extra = [
        u / one / cH[1],
        c / one / cH[1],
        u / one / uH[1],
        Q(10 * u, first[1]) / one,
        Q(first[1], cn["tenths_H"][1]),
        Q(first[0], cn["tenths_chips"][1]),
        Q(c * us["tenths_chips"][1], u * cn["tenths_chips"][1]),
        Q(c * us["known_kW"][1], u * cn["known_kW"][1]),
    ]
    comp = {
        "fleets": [c, u, *cn["tenths_H"], *us["tenths_H"]],
        "similar": [u * 1000, 20 * cn["tenths_H"][1], 21 * cn["tenths_H"][1]],
        "three": [
            int(1000 * covered(fleet, Q(1, 10), h, q, one))
            for q in (1, 4, 12)
            for fleet, units in ((c, cH), (u, uH))
            for h in units
        ],
        "threshold": [
            a
            for h, H in ((cH[2], uH[0]), (cH[1], uH[1]), (cH[0], uH[2]))
            for value in crossover(c, u, h, H, Q(1, 10))
            for a in value.as_integer_ratio()
        ],
        "orders": [n for row in slots for n in [row[0], row[2], row[3], row[4], row[5] or 0]],
        "trials": [i for row in trials for i in [*row, 75, 113]],
        "access": [cn["groups"]["910C"][0] // 10, *first, needed(u, 24), needed(u, 32)],
        "power": [*cn["known_kW"], *us["known_kW"]],
    }
    return {
        "timeline_columns": [
            "year",
            "CN fleet",
            "US fleet",
            "CN H",
            "US H",
            "CN/US stock",
            "US/CN H",
            "US/CN H per machine",
            "q at crossover min",
            "central",
            "max",
        ],
        "timeline": dated,
        "threshold_columns": [
            "own",
            "CN index",
            "US index",
            "enter",
            "leave",
            "critical own",
            "US interval nonempty",
        ],
        "thresholds": sensitivity,
        "order_columns": [
            "CN low",
            "central",
            "high",
            "US low",
            "central",
            "high",
            "mid lead",
            "all inputs lead",
            "CN additions mid",
            "US additions mid",
        ],
        "orders": orders,
        "supply_columns": ["allocations CN US", "CN served", "US served"],
        "unequal_at_four": [
            [str(dc) + " " + str(du), *middle(dc, du)]
            for dc, du in ((one, one), (one, one / 2), (one / 2, one))
        ],
        "q_breaks_and_ratios": rounded(extra, 8),
        "q_ratio_names": [
            "CN pass US",
            "CN full",
            "US full",
            "CN pass US with local designs only",
            "CN design share H",
            "CN design share units",
            "US/CN chips per robot",
            "US/CN kW per robot",
        ],
        "slot_columns": [
            "% floor",
            "scheduler",
            "load",
            "all 910C slots",
            "1% slots",
            "processors for CN fleet",
        ],
        "slots": slots,
        "failure_columns": [
            "baseline successes",
            "calls",
            "hybrid successes",
            "calls",
            "attempts each",
            "failed cap",
            "baseline calls/success",
            "hybrid calls/success",
            "implied ratio",
            "high hybrid calls",
            "min ratio",
            "min saving share",
            "tie calls per hybrid failure",
        ],
        "bounds": missing,
        "certificates": comp,
    }


def build():
    return evaluate(
        read(RECEIPTS),
        read(HERE / "vintage.json")["observed"]["stock_2022_25"],
        read(HERE / "rondo.json"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--root", type=Path)
    args = parser.parse_args()
    if args.root:
        audit(args.root)
    result = build()
    if read(OUT) != result:
        raise ValueError("Revisit crossover, availability and failed attempts")
    print(
        f"Verified {len(result['thresholds'])} intervals, {len(result['orders'])} orders, "
        f"{len(result['slots'])} eligibility rows and {len(result['bounds'])} failure bounds"
    )
