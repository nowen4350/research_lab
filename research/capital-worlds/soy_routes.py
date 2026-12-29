"""Accounting bounds for changes in one exporter's or buyer's physical flows."""

from collections import Counter, defaultdict, deque
from itertools import combinations

CN, US, BR, AR, UY, CA = 156, 842, 76, 32, 858, 124
OTHERS = (BR, AR, UY, CA)


def require(ok, context):
    if not ok:
        raise ValueError(context)


def tonnes(kg):
    return round(kg / 1000)


def delta(before, after):
    """Only for exhaustive ledgers. Missing destinations within them carry zero."""
    for side in (before, after):
        require(side and 0 not in side and min(side.values()) >= 0, "Invalid partner ledger")
    return {k: after.get(k, 0) - before.get(k, 0) for k in sorted(before.keys() | after.keys())}


def changes(d, target):
    focal = d.get(target, 0)
    rising = sum(v for k, v in d.items() if k != target and v > 0)
    falling = -sum(v for k, v in d.items() if k != target and v < 0)
    require(focal + rising - falling == sum(d.values()), "Partner changes do not sum")
    return focal, rising, falling


def turnover(before, after, target=CN):
    """Match new destinations to former ones after retaining their common volume.

    The minimum forces as many tonnes as possible through the exporter's net
    expansion/contraction. The maximum pairs the two opposite margins first.
    With unrestricted cancellations and new volumes the lower limit is zero.
    """
    focal, up, down = changes(delta(before, after), target)
    gaining = focal >= 0
    other = before if gaining else after
    gap = abs(focal)
    direction = 1 if gaining else -1
    net = focal + up - down
    lower = max(0, gap - max(0, direction * net))
    upper = min(gap, down if gaining else up)
    loose = min(gap, sum(v for k, v in other.items() if k != target))
    require(0 <= lower <= upper <= loose <= gap, "Reallocation bounds")
    return {
        "china": tonnes(focal),
        "elsewhere": tonnes(up - down),
        "total": tonnes(net),
        "paired": [tonnes(lower), tonnes(upper)],
        "loose_max": tonnes(loose),
    }


def receipts(before, after):
    """One importer's net gains. No threshold or ratio on a non-loss."""
    d = delta(before, after)
    us, up, down = changes(d, US)
    loss = max(0, -us)
    return {
        "us": tonnes(us),
        "brazil": tonnes(d.get(BR, 0)),
        "rest": tonnes(up - down - d.get(BR, 0)),
        "outside": tonnes(up - down),
        "outside_declines": tonnes(down),
        "total": tonnes(sum(d.values())),
        "filled": tonnes(min(loss, max(0, up - down))),
        "full": up - down >= loss if loss else None,
    }


def max_flow(edges, source, sink):
    """Augment by shortest paths. Verify the terminal cut and flow conservation."""
    require(source != sink and all(v >= 0 for v in edges.values()), "Network capacity")
    graph = defaultdict(dict)
    for (i, j), v in edges.items():
        require(i != j and (j, i) not in edges, "Ambiguous reverse edge")
        graph[i][j] = v
        graph[j][i] = 0
    value = 0
    while True:
        prev, queue = {source: None}, deque([source])
        while queue and sink not in prev:
            i = queue.popleft()
            for j, capacity in graph[i].items():
                if j not in prev and capacity > 0:
                    prev[j] = i
                    queue.append(j)
        if sink not in prev:
            break
        j, path = sink, []
        while j != source:
            path.append((prev[j], j))
            j = prev[j]
        step = min(graph[i][j] for i, j in path)
        for i, j in path:
            graph[i][j] -= step
            graph[j][i] += step
        value += step
    cut = sum(v for (i, j), v in edges.items() if i in prev and j not in prev)
    balance = Counter()
    for (i, j), capacity in edges.items():
        flow = capacity - graph[i][j]
        require(0 <= flow <= capacity, "Infeasible arc")
        balance[i] -= flow
        balance[j] += flow
    require(value == cut and balance == Counter({source: -value, sink: value}), "Incorrect flow")
    return value


def swaps(shifts, chain=False):
    """Capacity of a US–third market–new China source exchange, in kg.

    Exporters have positive nodes, buyers negative. Permit extra intermediaries
    only in the chain sensitivity. This is a feasible pairing of *net changes*.
    """
    require(US in shifts and min(shifts) > 0, "Missing US")
    gap = max(0, -shifts[US].get(CN, 0))
    graph = {(0, US): gap}
    for seller, row in shifts.items():
        for customer, x in row.items():
            require(customer > 0, "Destination code")
            if x > 0 and (chain or seller == US or customer == CN):
                graph[seller, -customer] = x
            if x < 0 and customer != CN and seller != US:
                graph[-customer, seller] = -x
    result = max_flow(graph, 0, -CN)
    if not chain:
        # Independent cut enumeration over the small set of growing suppliers.
        co = {i for i, d in shifts.items() if i != US and d.get(CN, 0) > 0}
        require(len(co) <= 10, "Too many suppliers for this audit")
        best = gap
        for size in range(len(co) + 1):
            for part in combinations(sorted(co), size):
                bound = sum(shifts[e][CN] for e in part)
                remaining = co.difference(part)
                for j, v in shifts[US].items():
                    if v > 0 and j != CN:
                        bound += min(v, sum(max(0, -shifts[e].get(j, 0)) for e in remaining))
                best = min(best, bound)
        require(best == result, "Buyer cuts disagree")
    return result
