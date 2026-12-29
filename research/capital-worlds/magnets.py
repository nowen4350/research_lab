"""Check the public campaign, or re-extract its observations with --inputs."""

import argparse
import json
import re
from dataclasses import asdict, replace
from fractions import Fraction
from functools import cache
from pathlib import Path

from magnet_case import ACTIONS, AWD, MODES, RWD, SLIPS, Bridge, compile_case, market, read
from magnet_market import Plant, auction, entry_game
from slot_bound import compile_rows, refine, score, switches

FEES = (0, 100, 350)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(x):
    if isinstance(x, Fraction):
        return x.numerator if x.denominator == 1 else str(x)
    raise TypeError(type(x))


def compact(data):
    text = json.dumps(data, default=numeric, indent=2)
    return re.sub(
        r"\[\s*(-?\d+(?:,\s+-?\d+)*)\s*\]", lambda m: "[" + " ".join(m[1].split()) + "]", text
    )


def solve(book, fees=FEES):
    """Ask for the decision FIRST. Use the full market later to audit the result."""
    local = cache(Plant.build)
    groups = compile_rows(book, local)
    partial = refine(groups, fees)
    stop = partial.trace[-1]

    other = cache(Plant.build)
    full = {r: r.value(other) for r in partial.floors}
    for r, x in full.items():
        check(partial.floors[r] <= x <= partial.ceilings[r], "Missed the true rival")
    witnesses = score(groups, fees, full)
    regrets = [w.regret for w in witnesses]
    for i, w in enumerate(witnesses):
        group = book[w.signal]
        chosen = auction(group, w.weights, i, fees[i])
        alt = auction(group, w.weights, w.alternative, fees[w.alternative])
        check(alt.net - chosen.net == w.regret, "Witness did not settle")
        check(stop.lower[i] <= w.regret <= stop.upper[i], "Unsound regret interval")
    best = tuple(i for i, r in enumerate(regrets) if r == min(regrets))
    check(best == stop.contenders, "Refinement dropped or added a minimizer")
    report = {
        "regret": regrets,
        "choose": [ACTIONS[i] for i in best],
        "calendars": [local.cache_info().misses, other.cache_info().misses],
        "bounds": [asdict(t) for t in partial.trace],
        "witnesses": [[ACTIONS[w.alternative], w.signal, w.weights] for w in witnesses],
    }
    return report, groups, partial, full


def realized(group, weights):
    """Chosen once for these weights. Last number uses the winning bid rule for each policy
    but picks the preparation retrospectively after seeing the outcome.
    """
    choices = [auction(group, weights, i, f) for i, f in enumerate(FEES)]
    hindsight = sum(n * max(a.paths[h].net_a for a in choices) for h, n in weights.items() if n)
    return {
        "bids": [a.bids[0] for a in choices] + [choices[0].bids[1]],
        "sales": [a.sale for a in choices],
        "net": [a.net for a in choices],
        "hindsight": Fraction(hindsight, sum(weights.values())),
        "outputs": {
            h: [
                [v.a.total, v.b.total, v.displaced, v.net_a, v.net_b]
                for a in choices
                for v in [a.paths[h]]
            ]
            for h, n in weights.items()
            if n
        },
    }


def lottery(book, groups, full):
    """What if the market cannot respond to the realized preparation?

    A row bounds regret against one fixed alternative. Here one law realizes
    all three entries of that row together. Check the primal and dual directly.
    """
    matrix = [[w.regret for w in xs] for xs in zip(*switches(groups, FEES, full), strict=True)]
    signals = ("clear", "stop", "profile")
    for i, signal in enumerate(signals):
        values = realized(book[signal], {"2024/timely": 1})["net"]
        check([values[i] - v for v in values] == matrix[i], "No simultaneous row witness")
    # Equalize the three rows and, separately, the three columns.
    skip, rush = Fraction(100, 500), Fraction(208, 558)
    policy = (skip, 1 - skip - rush, rush)
    dual = (1 - skip - Fraction(250, 558), skip, Fraction(250, 558))
    upper = [sum(p * r for p, r in zip(policy, row, strict=True)) for row in matrix]
    lower = [
        sum(p * r for p, r in zip(dual, col, strict=True)) for col in zip(*matrix, strict=True)
    ]
    check(min(*policy, *dual) >= 0 and sum(policy) == sum(dual) == 1, "Invalid mixture")
    check(max(upper) == min(lower), "Nonzero game gap")
    return {"switches": matrix, "mix": policy, "adversary": dual, "regret": max(upper)}


def responsive(leaf):
    """Use the midpoint only as a witness inside an open interval of entry costs."""
    skip, regular, rush = leaf.values()
    b = leaf.rival.value()
    check(skip == 0 and FEES[1] < regular == rush < b, "Different entry regions")
    low, high = b - regular, b
    cost = Fraction(low + high, 2)
    paths = {}
    for first in ("A", "B"):
        i, enters, sale, out = entry_game(leaf, FEES, cost, first)
        paths[first] = [ACTIONS[i], enters, sale, out.a.total, out.b.total, out.net_a, out.net_b]
    return {"open_interval": [low, high], "witness": cost, "first": paths}


def dependence(group):
    """Same marginals, different joint arrival and pull. Synthetic tickets only."""
    labels = ("2024/timely", "2024/fail", "2025/timely", "2025/fail")
    result = {}
    for name, weights in [
        ("aligned", [12, 0, 0, 4]),
        ("product", [9, 3, 3, 1]),
        ("opposed", [8, 4, 4, 0]),
    ]:
        law = dict(zip(labels, weights, strict=True))
        nets = realized(group, law)["net"]
        result[name] = [law, nets, ACTIONS[nets.index(max(nets))]]
    return result


def certificate(book, groups, partial, full, bridge):
    leaves = [r for g in groups.values() for r in g.values()]
    first = [next(iter(g.values())) for g in book.values()]
    return {
        "a_in": [x for leaf in first for x in leaf.options[0].plant.incoming],
        "b_in": [x for leaf in first for x in leaf.rival.plant.incoming],
        "calls": [
            x
            for h, leaf in book["clear"].items()
            if h.endswith("/timely")
            for x in leaf.options[0].plant.orders
        ],
        "terms": [
            first[0].options[2].bundles,
            first[0].rival.bundles,
            *bridge.a_ready[1:],
            SLIPS["slip"],
            *FEES[1:],
        ],
        "standard": [r.gains[1] for r in leaves],
        "rush": [r.gains[2] for r in leaves],
        "expanded": [full[r.rival] for r in leaves],
        "lower": [partial.floors[r.rival] for r in leaves],
        "critical": [
            full[groups[s]["2024/" + h].rival]
            for s, h in [("profile", "timely"), ("delay", "timely"), ("stop", "slip")]
        ],
    }


def coverage(graph):
    """For positive prior share, how much must the matched share multiply to catch up?"""
    old, new = graph["imports"]["kg"]
    end = graph["checks"]["china_2025"]["kg"]["4"]
    windows = {
        "Q2": (sum(old[:3]), sum(new[:3])),
        "through_July": (sum(old[:4]), sum(new[:4])),
        "Q3": (sum(old[3:]), sum(new[3:])),
        "through_December": tuple(end[:2]),
    }
    check(windows["through_July"][0] - windows["through_July"][1] == end[2], "Peak exposure moved")
    return {label: [prior, now, Fraction(prior, now)] for label, (prior, now) in windows.items()}


def study(graph, docs):
    case = compile_case(graph, docs)
    bridge = Bridge()
    book = market(case, bridge)
    main, groups, partial, full = solve(book)
    checks = {
        "pooled_signals": {
            "pooled": {f"{s}/{h}": leaf for s, g in book.items() for h, leaf in g.items()},
        },
        "without_stop": {s: book[s] for s in MODES if s != "stop"},
        "no_increment": market(case, replace(bridge, tasks=case.documented_increment())),
        "ignore_rival": market(case, replace(bridge, b_ready=None)),
        "later_rival": market(case, replace(bridge, b_ready=3)),
        "awd": market(compile_case(graph, docs, AWD), bridge),
        "smooth": market(case, replace(bridge, smooth=True)),
        "consumption": market(case, replace(bridge, metric="consumption_kg")),
        "articles": market(case, replace(bridge, metric="articles")),
        **{
            f"protected_{k}": market(case, replace(bridge, protected_a=k))
            for k in (2000, 2207, 2208, 2209)
        },
        **{f"b_stock_{k}": market(case, replace(bridge, b_stock=k)) for k in (217, 218, 219)},
    }
    sensitivity = {}
    for name, scenario in checks.items():
        result = solve(scenario)[0]
        sensitivity[name] = [
            result["regret"],
            result["choose"],
            sum(t["query"][-3] == 3 for t in result["bounds"] if t["query"]),
        ]
    timely = {"2024/timely": 1}
    return {
        "order": [ACTIONS, MODES, list(book["clear"])],
        "matched_kg": coverage(graph),
        "gate_missing_by_september": case.gates,
        "scenario": asdict(bridge),
        "fees": FEES,
        "main": main,
        "lottery": lottery(book, groups, full),
        "entry": responsive(book["profile"]["2025/timely"]),
        "dependence": dependence(book["profile"]),
        "sensitivity": sensitivity,
        "settlements": {
            "profile": realized(book["profile"], timely),
            "same_totals": realized(checks["smooth"]["profile"], timely),
            "same_totals_slip": realized(checks["smooth"]["profile"], {"2024/slip": 1}),
            "stop": realized(book["stop"], timely),
            "failure_risk": realized(book["stop"], {"2024/timely": 1, "2025/fail": 1}),
            "pull_2025": realized(book["profile"], {"2025/timely": 1}),
        },
        "certificate": certificate(book, groups, partial, full, bridge),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", type=Path, help="Directory with the archived documents")
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--emit", action="store_true", help="Print the regenerated study JSON")
    modes.add_argument("--scenario", action="store_true", help="Solve a custom hypothetical deal")
    ap.add_argument("--stock-b", type=int, default=0)
    ap.add_argument("--protected-a", type=int, default=0, help="Unaffected A bundles per month")
    ap.add_argument("--ready-b", choices=["may", "july", "never"], default="may")
    ap.add_argument("--awd", action="store_true")
    ap.add_argument("--fees", type=int, nargs=2, metavar=("STANDARD", "RUSH"), default=FEES[1:])
    ap.add_argument("--exclude-stop", action="store_true")
    args = ap.parse_args()
    graph = read("magnet-graph.json")
    docs = read("magnet-files.json")["documents"]
    if args.inputs:
        from magnet_sources import extract

        observed = extract(args.inputs)
        check(observed and all(graph[k] == v for k, v in observed.items()), "Changed graph inputs")
    if args.scenario:
        case = compile_case(graph, docs, AWD if args.awd else RWD)
        bridge = Bridge(
            protected_a=args.protected_a,
            b_stock=args.stock_b,
            b_ready={"may": 1, "july": 3, "never": None}[args.ready_b],
        )
        book = market(case, bridge)
        if args.exclude_stop:
            del book["stop"]
        check(min(args.fees) >= 0, "Negative fee")
        print(json.dumps(solve(book, (0, *args.fees))[0], default=numeric, indent=2))
        return
    if (
        args.awd
        or args.protected_a
        or args.stock_b
        or args.ready_b != "may"
        or tuple(args.fees) != FEES[1:]
        or args.exclude_stop
    ):
        ap.error("Add --scenario for hypothetical inputs")
    result = study(graph, docs)
    text = compact(result)
    if args.emit:
        print(text)
        return
    check(json.loads(text) == read("magnet-results.json"), "Changed campaign")
    if args.inputs:
        print(
            f"{len(docs)} files, {sum(graph['checks']['fields'])} overlapping fields, 4 GM tables"
        )
    cases = len(result["certificate"]["lower"])
    print(
        f"{cases} joint paths, {len(result['sensitivity'])} challenges, "
        f"{len(result['settlements'])} settlements"
    )
    print("Regret in contribution units", result["main"]["regret"], result["main"]["choose"])


if __name__ == "__main__":
    main()
