"""Exact set identification conditional on the court's counts and total.

Different dockets are distinct in these counts. No distribution over possible
sets is inferred. Use the original integer amounts, not estimates of use.
"""

from collections import Counter, defaultdict
from math import comb, floor, fsum

from objection_archive import SELLERS
from objection_casters import compatible
from objection_csi import RETAINED_END, RETAINED_KT, SIZE, START
from objection_forms import CSI
from objection_harbor import CSI_CODES, JAPAN_MEXICO
from objection_inputs import us_date
from objection_supply import orders


def choices(weights, n, target):
    """Sparse exact coefficients of product (1 + y x^weight), truncated."""
    if n < 0 or target < 0:
        raise ValueError("Negative target")
    rows = [Counter() for _ in range(n + 1)]
    rows[0][0] = 1
    for count, w in enumerate(weights, 1):
        if not isinstance(w, int) or w <= 0:
            raise ValueError("Positive integer weights only")
        for k in range(min(n, count), 0, -1):
            for q, v in rows[k - 1].items():
                if q + w <= target:
                    rows[k][q + w] += v
    return rows


def subtotals(a, b, n, target):
    """Counts by tonnes (in the given units) coming from set A."""
    x, y = choices(a, n, target), choices(b, n, target)
    return {
        w: c
        for w in range(target + 1)
        if (c := sum(x[j][w] * y[n - j][target - w] for j in range(n + 1)))
    }


class Bundles:
    """Two constrained routes, everything else flexible.

    Tabulate the counts for each constrained subtotal and sum over the free
    complement. Pack the polynomials in a large integer for exact convolution.
    Up to degree n in the selection count, no coefficient can equal the radix
    since each coefficient counts subsets of a fixed size of the same menu.
    """

    def __init__(self, first, second, flexible, n, target):
        total = len(first) + len(second) + len(flexible)
        if not 0 < n <= total or not target > 0:
            raise ValueError("Bad selection")
        self.n, self.target = n, target
        self.bits = max(comb(total, j) for j in range(n + 1)).bit_length()
        self.mask = (1 << self.bits) - 1

        def encode(weights):
            return [
                sum(count << (w * self.bits) for w, count in row.items())
                for row in choices(weights, n, target)
            ]

        self.a, self.b, self.c = map(encode, (first, second, flexible))

    def count(self, cap_a=None, cap_b=None):
        def crop(rows, cap):
            if cap is None:
                return rows
            if cap < 0:
                raise ValueError("Negative capacity")
            mask = (1 << ((min(cap, self.target) + 1) * self.bits)) - 1
            return [v & mask for v in rows]

        a, b = crop(self.a, cap_a), crop(self.b, cap_b)
        m = (1 << ((self.target + 1) * self.bits)) - 1
        # The complement's selected count is fixed by the two constrained groups.
        packed = 0
        for j in range(self.n + 1):
            if not self.c[self.n - j]:
                continue
            ab = sum(a[i] * b[j - i] for i in range(j + 1)) & m
            packed += ab * self.c[self.n - j]
        return (packed >> (self.target * self.bits)) & self.mask


def candidates(book, inputs):
    items = [
        x
        for x in orders(book, inputs, "bulk_us")
        if x.req.buyer == CSI
        and START <= us_date(x.req.received) <= RETAINED_END
        and "BRAZIL" not in x.req.origins
    ]
    if (
        len(items) != 143
        or {x.req.origins for x in items} != {(o,) for o in JAPAN_MEXICO}
        or {x.req.code for x in items} != CSI_CODES
        or any(x.form.lead != 80 or x.form.shipments != 45 or x.tonnes % 1000 for x in items)
    ):
        raise ValueError("Wrong candidate universe")
    return items


def divide(items, *, width, literal=False):
    groups = defaultdict(list)
    for x in items:
        sites = compatible(x, width=width, explicit=literal).sites
        group = {
            ("granite",): "granite",
            ("valley",): "valley",
            ("gary", "granite"): "shared",
            (): "uncovered",
        }[sites]
        if (group == "granite" and x.req.origins != ("JAPAN",)) or (
            group == "valley" and x.req.origins != ("MEXICO",)
        ):
            raise ValueError("Wrong route-origin restriction")
        groups[group].append(int(x.tonnes // 1000))
    return groups


def early(items, bounds, matched):
    """Sandwich the counts even without the 31 docket identities or tender dates.

    The lower test dedicates Gary to the shared class, including every shipment
    of the whole 1.373 Mt there if necessary. The upper test excludes only
    choices which overload a unique site even with the broadest common window.
    """
    results = {}
    control = choices([int(x.tonnes // 1000) for x in items], SIZE, RETAINED_KT)[SIZE][RETAINED_KT]
    if not control:
        raise ValueError("No admissible 31-set")
    results["all_count"] = str(control)
    known = {x.req.doc: x for x in matched}
    subset = [known[x.req.doc] for x in items if x.req.doc in known]
    jp = [int(x.tonnes // 1000) for x in items if x.req.origins == ("JAPAN",)]
    mx = [int(x.tonnes // 1000) for x in items if x.req.origins == ("MEXICO",)]
    split = subtotals(jp, mx, SIZE, RETAINED_KT)
    if sum(split.values()) != control:
        raise ArithmeticError("Origin counts")
    results["both_origins_count"] = str(control - split.get(0, 0) - split.get(RETAINED_KT, 0))
    results["matched_items"] = len(subset)
    for key, scope, width, literal in [
        ("relaxed", items, False, False),
        ("width", items, True, False),
        ("native", subset, True, False),
        ("literal", subset, False, True),
    ]:
        g = divide(scope, width=width, literal=literal)
        possible = Bundles(g["granite"], g["valley"], g["shared"], SIZE, RETAINED_KT)
        count = possible.count()
        if key == "relaxed" and count != control:
            raise ValueError("Two count methods differ")
        rates = {}
        for name, scenario in bounds.items():
            if name not in ({"site", "letter", "late"} if key == "relaxed" else {"site"}):
                continue
            lower, upper = scenario["inner"], scenario["outer"]
            if lower["gary"]["t"] < RETAINED_KT * 1000:
                raise ValueError("Gary cannot take every shared lot")
            low, high = [
                possible.count(*(floor(record[s]["t"] / 1000) for s in ("granite", "valley")))
                for record in (lower, upper)
            ]
            if not 0 <= low <= high <= count:
                raise ArithmeticError("Inconsistent counts")
            rates[name] = {
                "sufficient_count": str(low),
                "at_most_count": str(high),
                "share_range": [round(k / control, 9) for k in (low, high)],
            }
        results[key] = {
            "classes": {k: [len(v), sum(v)] for k, v in g.items()},
            "routable_count": str(count),
            "schedules": rates,
        }
    return results


def late(episodes):
    rows = [
        e
        for e in episodes
        if e.r.buyer == "CALIFORNIA STEEL INDUSTRIES INC"
        and str(e.r.day).startswith("2020-04")
        and e.late == "DENIED"
    ]
    answer = {}
    # GCD in the published orders is 200 tonnes. Keep dockets distinct.
    for label, menu in [("denied", rows), ("us_link", [e for e in rows if SELLERS[1] in e.unique])]:
        if any(e.r.kg % 200_000 for e in menu):
            raise ValueError("Wrong 2020 dose unit")
        alloy, plain = [], []
        for e in menu:
            (alloy if e.r.code == "7224900055" else plain).append(int(e.r.kg // 200_000))
        counts = subtotals(alloy, plain, 14, 278_800 // 200)
        answer[label] = {
            "dockets": len(menu),
            "t": round(fsum(e.r.tonnes for e in menu), 3),
            "possible_14_sets": sum(counts.values()),
            "by_alloy_t": {str(k * 200): v for k, v in counts.items()},
        }
    return answer
