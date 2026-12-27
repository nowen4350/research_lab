from fractions import Fraction as Q
from itertools import product

import pytest
from host_activity import Traffic
from host_capacity import limits, redirect
from host_load import Market, Solution, multiple, neighbors, solve, stress
from host_quotes import Item, Offer


def test_every_partition():
    comparisons = 0
    ids = range(2)
    cuts = [set(), {0}, {1}, {0, 1}]
    for menus in product(cuts, repeat=2):
        links = dict(enumerate(menus))
        for base in product(range(3), repeat=2):
            s = dict(enumerate(base))
            for demand in product(range(3), repeat=2):
                d = dict(enumerate(demand))
                z = solve(d, s, links)
                candidates = []
                factors = [Q(0)]
                for cut in cuts:
                    c = sum(s[j] for j in neighbors(links, cut))
                    candidates.append(sum(d[i] for i in ids if i not in cut) + c)
                    if c:
                        factors.append(Q(sum(d[i] for i in cut if any(s[j] for j in links[i])), c))
                assert z.value == min(candidates)
                assert multiple(d, s, links)[0] == max(factors)
                comparisons += 1
    assert comparisons == 1296


def test_failures():
    d, s, g = {"m": 3}, {"a": 2}, {"m": {"a"}}
    for z in [
        Solution(1, {("m", "a"): 1}, {"m"}),
        Solution(3, {("m", "a"): 3}, {"m"}),
        Solution(2, {("m", "b"): 2}, {"m"}),
        Solution(2, {("m", "a"): 2}, set()),
    ]:
        with pytest.raises(ValueError):
            z.validate(d, s, g)
    with pytest.raises(ValueError):
        solve({"m": 0.1}, s, g)
    with pytest.raises(ValueError):
        solve(d, {}, g)


def test_binding():
    m = Market(
        {("t", "a"): 5, ("m", "b"): 1, ("t", "x"): 12, ("u", "x"): 2},
        {"t": {"a", "x"}, "m": {"b"}, "u": {"x"}},
        {"a": "SG", "x": "US", "b": ""},
    )
    z = stress(m, "withoutUS")
    assert z["demand"] == 20 and z["kept"] == 5
    assert z["noOptions"] == [2, 3] and z["minFactor"] == "17/5"
    assert z["atDouble"] == 10 and z["reachable"] == 17


def test_markups():
    def row(ident, name, price):
        return Offer(
            name,
            ident,
            "US" if name == "X" else "DE",
            (),
            "fp",
            Q(price),
            None,
            None,
            False,
            False,
            False,
        )

    def order(ident, price):
        return Item(ident, "C", "maker", (row(ident, "X", 4), row(ident, "Z", price)), 0, True)

    def case(name, count):
        return Traffic(count, None, 30, "", "", count)

    items = [order("m", 5), order("n", 6)]
    tables = {
        "m": (0, {("X", "m"): case("X", 3), ("Z", "m"): case("Z", 1)}),
        "n": (0, {("X", "n"): case("X", 1), ("Z", "n"): case("Z", 2)}),
    }

    def result(mark, rule="pooled"):
        return limits(redirect(items, tables, "C", "withoutUS", mark, rule), rule, True)

    assert result(1)["quoted"] == 3
    assert result(Q(5, 4))["quoted"] == 6
    assert result(Q(5, 4))["floor90"] is None
    assert result(None)["floor90"] == [23334, 6, 7]
    assert result(None, "dedicated")["twice"] == 5
    assert result(None, "committed")["twice"] == 6
    with pytest.raises(ValueError):
        result(Q(1, 2))
