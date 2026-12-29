"""Optional independent check after compilation. No dispatch or peak formula in the oracles."""

from fractions import Fraction
from functools import cache
from itertools import product

from magnet_case import AWD, Bridge, compile_case, market, read
from scipy.optimize import linprog
from scipy.sparse import csr_array
from scipy.sparse.csgraph import maximum_flow
from trade_forecast_data import check


@cache
def service(p, arrival=None, lot=0):
    """Supply arcs from a source, carry arcs forward and monthly sales arcs to a sink."""
    n = len(p.orders)
    cap = [[0] * (n + 2) for _ in range(n + 2)]
    for i in range(n):
        cap[n][i] = p.incoming[i] + p.opening * (i == 0) + lot * (i == arrival)
        cap[i][n + 1] = min(p.orders[i], p.slots[i])
        if i + 1 < n:
            cap[i][i + 1] = sum(p.orders)
    value = int(maximum_flow(csr_array(cap), n, n + 1).flow_value)
    check(value == p.build(arrival, lot).total, "Flow differs from causal dispatch")
    return value


def extra(r):
    return r.plant.margin * (service(r.plant, r.arrival, r.bundles) - service(r.plant))


def advantage(chosen, alternate):
    """Maximize E[alternate] - u over hidden masses with u >= E[chosen] and u >= 0.

    The common null atom secures zero. Thus also allowing the alternative to
    pass cannot raise the optimum. No enumeration of simplex crossings.
    """
    n = len(chosen)
    check((0, 0) in zip(chosen, alternate, strict=True), "Missing null atom")
    result = linprog(
        c=[-x for x in alternate] + [1],
        A_ub=[chosen + [-1]],
        b_ub=[0],
        A_eq=[[1] * n + [0]],
        b_eq=[1],
        bounds=(0, None),
        method="highs",
    )
    check(result.success, result.message)
    return -result.fun


def main():
    graph, docs = read("magnet-graph.json"), read("magnet-files.json")["documents"]
    case = compile_case(graph, docs)
    result = read("magnet-results.json")
    fees = result["fees"]
    base = market(case)
    books = {
        "main": base,
        "awd": market(compile_case(graph, docs, AWD)),
        "without_stop": {s: g for s, g in base.items() if s != "stop"},
        "pooled_signals": {"one": {(s, h): leaf for s, g in base.items() for h, leaf in g.items()}},
        "smooth": market(case, Bridge(smooth=True)),
        "later_rival": market(case, Bridge(b_ready=3)),
        "ignore_rival": market(case, Bridge(b_ready=None)),
        "no_increment": market(case, Bridge(tasks=0)),
        "articles": market(case, Bridge(metric="articles")),
        "consumption": market(case, Bridge(metric="consumption_kg")),
        **{f"protected_{a}": market(case, Bridge(protected_a=a)) for a in (2000, 2207, 2208, 2209)},
        **{f"b_stock_{b}": market(case, Bridge(b_stock=b)) for b in (217, 218, 219)},
    }
    expected = {k: row[0] for k, row in result["sensitivity"].items()}
    expected["main"] = result["main"]["regret"]
    check(len(books) > 1 and books.keys() == expected.keys(), "Reconcile challenge lists")
    count, largest = 0, 0.0
    for key, book in books.items():
        regrets = [0.0] * len(fees)
        for group in book.values():
            net = [
                [extra(leaf.options[i]) - extra(leaf.rival) for leaf in group.values()]
                for i in range(len(fees))
            ]
            for i, j in product(range(len(fees)), repeat=2):
                gain = advantage(net[i], net[j]) + fees[i] - fees[j]
                regrets[i] = max(regrets[i], gain)
                count += 1
        error = max(
            abs(x - float(Fraction(y))) for x, y in zip(regrets, expected[key], strict=True)
        )
        check(error <= 1e-8, f"LP mismatch in {key}: {regrets} vs {expected[key]}")
        largest = max(error, largest)
    flows = service.cache_info().misses
    check(count and flows, "No independent comparisons")
    print(len(books), "cases,", flows, "flow problems,", count, "LPs, max absolute error", largest)


if __name__ == "__main__":
    main()
