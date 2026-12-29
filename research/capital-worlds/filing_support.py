"""Can the decision vary conditional on both applicant and product grant totals?

Post-score only. All links use the predeclared native PDF answers. Recovery
experiments change the risk set or posit missing binary labels, never replace
a known response. No public record identifiers are returned.
"""

import math
from collections import Counter, defaultdict
from itertools import combinations, product

import numpy as np
from filing_applicants import alias
from filing_measurement import cycle_support
from filing_replication import ODDS
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import bellman_ford, dijkstra

DELIVERED = {"linked", "no_fields", "incomplete", "encrypted", "code"}
FAILED = {"oversize", "http_403"}


def order_limits(edges):
    """Eliminate a vertex adding the fewest new pairs between its neighbors."""
    graph = defaultdict(set)
    degrees = Counter()
    granted = Counter()
    for a, b, g, _ in edges:
        graph[a].add(b)
        graph[b].add(a)
        for v in (a, b):
            degrees[v] += 1
            granted[v] += g

    def cost(v):
        nb = graph[v]
        connections = sum(j not in graph[i] for i, j in combinations(nb, 2))
        return (connections, len(nb), v)

    order = []
    while graph:
        v = min(graph, key=cost)
        order.append(v)
        remaining = graph.pop(v)
        for j in remaining:
            graph[j].remove(v)
            graph[j].update(remaining - {j})
    return order, degrees, granted


def exact_partition(rows, *, marginals=False):
    """Counts of grant allocations by change in the number of awarded claims.

    An edge factor contributes either no grant, or one grant at each end.
    A table key packs the accumulated vertex totals in disjoint integer fields
    with a spare high bit. A value is a polynomial in the number of grants on
    positive claims, evaluated at a base larger than 2 ** number of edges.
    Because no coefficient can exceed the number of assignments, additions and
    multiplications can never carry from one coefficient into the next.

    Sum out a vertex as soon as all incident factors meet. Reject a subtotal
    that uses more grants or denials than allowed anywhere on the boundary.
    Rows are distinct even when both endpoints coincide. Supply mobile edges
    only for efficiency. The result is a distribution of *differences*, so all
    the fixed edges have already canceled.

    For marginals store the number of allocations followed by the counts
    granting each edge, in fields the same width. When two disjoint factors
    meet, each edge count multiplies by the other factor's number of
    allocations. This gives all first derivatives of the generating
    polynomial at one in one traversal.
    """
    edges = [((0, a), (1, b), g, x) for a, b, g, x in rows]
    if not edges:
        return (1, []) if marginals else {0: 1}
    order, degrees, grant = order_limits(edges)
    if any(x not in (0, 1) or y not in (0, 1) for _, _, x, y in edges):
        raise ValueError("Not binary")
    stride = 1 + max(degrees.values()).bit_length()
    shift = {v: i * stride for i, v in enumerate(order)}
    bit = {v: 1 << b for v, b in shift.items()}
    mask = (1 << stride) - 1
    fence = sum(1 << (b + stride - 1) for b in shift.values())
    width = len(edges) + 1
    digits = (1 << width) - 1

    def multiply(left, right):
        if not marginals:
            return left * right
        a, b = left & digits, right & digits
        return left * b + right * a - a * b

    parts = []
    target = sum(x * g for _, _, g, x in edges)
    for i, (a, b, _, x) in enumerate(edges):
        weight = 1 + (1 << (width * (i + 1))) if marginals else 1 << (width * x)
        parts.append((Counter((a, b)), {0: 1, bit[a] + bit[b]: weight}))
    for v in order:
        near = [(d, t) for d, t in parts if v in d]
        parts = [(d, t) for d, t in parts if v not in d]
        near.sort(key=lambda item: len(item[1]))
        degree, table = near[0]
        for right, other in near[1:]:
            degree += right
            lo = sum(max(0, grant[u] + n - degrees[u]) * bit[u] for u, n in degree.items())
            hi = sum(min(n, grant[u]) * bit[u] for u, n in degree.items())
            result = defaultdict(int)
            if len(table) * len(other) > 20_000_000:
                raise ValueError("Graph exceeds exact join budget")
            # A subtraction sets a guard bit on the lowest overdrawn field.
            for i, w in table.items():
                for j, q in other.items():
                    key = i + j
                    if not (((key - lo) | (hi - key)) & fence):
                        result[key] += multiply(w, q)
                if len(result) > 90000:
                    raise ValueError("Graph exceeds exact table budget")
            table = result

        # A lone incident factor still needs its exact margin imposed.
        if len(near) == 1:
            table = {k: w for k, w in table.items() if ((k >> shift[v]) & mask) == grant[v]}
        offset = grant[v] * bit[v]
        del degree[v]
        if not table or any(((k >> shift[v]) & mask) != grant[v] for k in table):
            raise ValueError("Infeasible grant table")
        parts.append((degree, {k - offset: w for k, w in table.items()}))
    value = 1
    for _, t in parts:
        value = multiply(value, t[0])
    if marginals:
        total = value & digits
        grants = [(value >> (width * (i + 1))) & digits for i in range(len(edges))]
        if total < 1 or any(y > total for y in grants):
            raise ValueError("Invalid fixed-margin inclusion counts")
        return total, grants
    out = {}
    degree = -target
    while value:
        coefficient = value & digits
        if coefficient:
            out[degree] = coefficient
        degree += 1
        value >>= width
    if out.get(0, 0) < 1:
        raise ValueError("Missing observed margins")
    return out


def mobile(rows):
    if not rows:
        return []
    flags = cycle_support([(a, b, g) for a, b, g, _ in rows])
    return [r for r, v in zip(rows, flags, strict=True) if v]


def recovery(edges):
    """Fewest missing responses needed for a cycle, then minimum cycle length."""
    if not edges:
        return None
    vertices = sorted({(0, a) for a, _, _, _ in edges} | {(1, b) for _, b, _, _ in edges})
    index = {v: i for i, v in enumerate(vertices)}
    base = len(edges) + 1
    arcs = {}
    for a, b, g, x in edges:
        start, end = index[0, a], index[1, b]
        if not g:
            start, end = end, start
        # Parallel arcs have identical destinations. Keep the cheapest.
        weight = 1 + base * (x < 0)
        arcs[start, end] = min(arcs.get((start, end), weight), weight)
    n = len(vertices)
    start, end = zip(*arcs, strict=True)
    graph = csr_matrix((list(arcs.values()), (start, end)), shape=(n, n))
    distances = dijkstra(graph, directed=True)
    best = min(w + distances[v, u] for (u, v), w in arcs.items())
    if not np.isfinite(best):
        return None
    missing, length = divmod(int(best), base)
    return {"unknown": missing, "length": length}


def diagnostics(histogram):
    """Finite conditional law. Gain is total log probability, not per row."""
    n = sum(histogram.values())
    if n < 1 or histogram.get(0, 0) < 1:
        raise ValueError("Missing reference assignment")
    return {
        "uniform_upper_tail": sum(y for x, y in histogram.items() if x >= 0) / n,
        "observed_minus_mean": -sum(x * y for x, y in histogram.items()) / n,
        "log_gain": math.log(n)
        - math.log(math.fsum(y * float(ODDS) ** x for x, y in histogram.items())),
    }


def complete(rows, favorable):
    return [(a, b, g, x if x >= 0 else (g if favorable else 1 - g)) for a, b, g, x in rows]


def envelope(edges):
    """Sharp conditional bounds over all assignments to the missing responses.

    For any hypothetical allocation h and actual grants g, the difference
    sum (h-g)*x decreases weakly when any missing report x is set to g
    instead of 1-g. This works simultaneously for all allocations. With
    odds above one it maximizes log gain and minimizes the upper tail.
    """
    unknown = sum(x < 0 for _, _, _, x in edges)
    worst = exact_partition(complete(edges, False))
    best = exact_partition(complete(edges, True)) if unknown else worst
    n = sum(best.values())
    if sum(worst.values()) != n:
        raise ValueError("Missingness changed the conditional margins")
    lo, hi = diagnostics(worst), diagnostics(best)
    result = {
        "mutable": len(edges),
        "unreadable": unknown,
        "allocations": str(n),
        "bounds": {name: sorted((lo[name], hi[name])) for name in lo},
    }
    if not unknown:
        common = math.gcd(*best.values())
        result["relative_counts"] = {str(k): v // common for k, v in sorted(best.items())}
    if 0 < unknown <= 8:
        flat = 0
        for bits in product((0, 1), repeat=unknown):
            answers = iter(bits)
            allocated = [(a, b, g, x if x >= 0 else next(answers)) for a, b, g, x in edges]
            spectrum = exact_partition(allocated)
            info = diagnostics(spectrum)
            flat += int(len(spectrum) == 1)
            for key, value in info.items():
                low, high = result["bounds"][key]
                if not low - 1e-12 <= value <= high + 1e-12:
                    raise ValueError("Conditional envelope missed a feasible assignment")
        result["flat_completions"] = flat
        result["completions"] = 2**unknown
    return result


def extra_one(edges, delivered):
    """Add any one unavailable document. Fixed edges in the full graph cannot move."""
    have = [r for r in edges if r[:2] in delivered]
    missing = [r for r in edges if r[:2] not in delivered]
    totals = []
    tails = []
    for record in missing:
        values = exact_partition(complete(mobile(have + [record]), True))
        totals.append(sum(values.values()))
        tails.append(diagnostics(values)["uniform_upper_tail"])
    if not totals:
        raise ValueError("No unseen support")
    return {
        "mobile_candidates": len(missing),
        "max_allocations": max(totals),
        "min_upper_tail": min(tails),
        "below_005": sum(v < 0.05 for v in tails),
    }


def extreme_ties(edges, favorable):
    """Certify that no feasible award assignment beats the observed one.

    A unit of flow along an arc means toggling that grant. Cost is the
    decrease in overlap with a positive claim, or the opposite for the lower
    endpoint. Under the two completions in this study there is no negative
    cycle. Bellman-Ford fails if this ceases to be true. Count the optimum
    allocations using arcs on zero-cost cycles only.
    """
    ordered = complete(edges, favorable)
    vertices = sorted({(0, a) for a, _, _, _ in ordered} | {(1, b) for _, b, _, _ in ordered})
    index = {v: i for i, v in enumerate(vertices)}
    arcs = {}
    for a, b, g, x in ordered:
        u, v = index[0, a], index[1, b]
        arcs[(u, v) if g else (v, u)] = (2 * g - 1) * x * (1 if favorable else -1)
    if not ordered or len(arcs) != len(edges):
        raise ValueError("Expected distinct first applications")
    n = len(index)
    graph = csr_matrix((list(arcs.values()), tuple(zip(*arcs, strict=True))), shape=(n, n))
    # Explicit sparse zeros are real arcs. A zero circulation uses only
    # zero reduced-cost arcs, and any circulation on such arcs has cost zero.
    distance = bellman_ford(graph, directed=True)
    tied = [
        r
        for r, ((u, v), cost) in zip(ordered, arcs.items(), strict=True)
        if cost + distance[v, u] == 0
    ]
    spectrum = exact_partition(tied)
    if set(spectrum) != {0} or len(tied) == len(edges):
        raise ValueError("No certified strict endpoint")
    return spectrum[0]


def row(post, answer, width=10):
    x = answer.outcome("neither") if answer.status == "linked" else -1
    return (post.name, post.code[:width], post.label, x)


def first_records(items, pooled):
    if (
        not items
        or len({p.pair for p, a in items}) != len(items)
        or any(a.status not in DELIVERED | FAILED for p, a in items)
    ):
        raise ValueError("Ambiguous first-record membership")
    visible = [(p, a) for p, a in items if a.status == "linked"]
    delivered = {(p.name, p.code) for p, a in items if a.status in DELIVERED}
    data = {}
    for key, values in [
        ("linked", visible),
        ("plus_no_fields", [(p, a) for p, a in items if a.status in {"linked", "no_fields"}]),
        ("pdf", [(p, a) for p, a in items if a.status in DELIVERED]),
        ("attempts", items),
    ]:
        plain = [row(p, a) for p, a in values]
        change = mobile(plain)
        status = {p.pair: a.status for p, a in values}
        result = {
            "n": len(plain),
            "mutable": len(change),
            "by_status": dict(Counter(status[a, b] for a, b, _, _ in change)),
            "shortest": recovery(change),
        }
        if not (key == "attempts" and pooled):
            result["conditional"] = envelope(change)
        if key == "attempts":
            result["one_more"] = extra_one(change, delivered)
            result["max_ties"] = extreme_ties(change, True)
            result["min_ties"] = extreme_ties(change, False)
        data[key] = result
    data["alias"] = len(mobile([(alias(p.name), *row(p, a)[1:]) for p, a in visible]))
    for width in (8, 6):
        data[str(width)] = envelope(mobile([row(p, a, width) for p, a in visible]))
    return data


def with_repeats(items):
    linked = [row(p, a) for p, a in items if a.status == "linked"]
    by_pair = defaultdict(list)
    for name, code, g, x in linked:
        by_pair[name, code].append((g, x))
    mixed = [v for v in by_pair.values() if len({g for g, x in v}) > 1]
    informative = [v for v in mixed if len({x for g, x in v}) > 1]
    cells = [((a, b), b, g, x) for a, b, g, x in linked]
    return {
        "n": len(linked),
        "pairs": len(by_pair),
        "mixed": len(mixed),
        "informative": len(informative),
        "informative_n": sum(map(len, informative)),
        "additive": envelope(mobile(linked)),
        "pair": envelope(mobile(cells)),
    }


def support(attempts, samples):
    """attempts holds true disposition, original answer result and first-post flag."""
    report = {}
    for label, keys in (("1", (1,)), ("2", (2,)), ("both", (1, 2))):
        items = [r for n in keys for r in attempts[n]]
        first = [(p, a) for p, a, initial in items if initial]
        all_posts = [r.post for n in keys for r in samples[n].rows]
        data = first_records(first, label == "both")
        data["with_repeats"] = with_repeats([(p, a) for p, a, _ in items])
        data["index"] = {}
        for scope, posts in (
            ("first", [r.post for n in keys for r in samples[n].first]),
            ("all", all_posts),
        ):
            data["index"][scope] = {
                "n": len(posts),
                "mutable": len(mobile([(p.name, p.code, p.label, -1) for p in posts])),
            }
        report[label] = data
    pooled = report["both"]["attempts"]
    total = math.prod(
        int(report[label]["attempts"]["conditional"]["allocations"]) for label in ("1", "2")
    )
    pooled["allocations_at_least"] = total
    pooled["max_tail_at_most"] = pooled["max_ties"] / total
    pooled["min_tail_at_most"] = pooled["min_ties"] / total
    return report
