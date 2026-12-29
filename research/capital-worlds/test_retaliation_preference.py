"""Compare the two sweeps and family exclusion solver with exhaustive searches."""

from fractions import Fraction as F
from itertools import combinations, product
from random import Random

import pytest
from retaliation_preference import GRID, compare, exclusions, fewest, objectives, regret
from retaliation_preference_plan import integer, population


def brute(lines):
    coords = [(F(x), F(y - x)) for x, y in [*lines, (0, 0)]]
    cuts = {F(0), F(1)}
    for (c, m), (b, n) in combinations(coords, 2):
        if m != n and 0 <= (b - c) / (m - n) <= 1:
            cuts.add((b - c) / (m - n))
    values = [([c + m * a for c, m in coords], a) for a in cuts]
    return min((max(v), a) for v, a in values), min(sum(x > 0 for x in v) for v, _ in values)


def test_sweeps_against_exhaustive_intersections():
    options = list(product((-2, 0, 1), repeat=2))
    for lines in product(options, repeat=3):
        assert brute(lines) == (regret(lines), fewest(lines))
    r = Random(57)
    for _ in range(80):
        lines = [(F(r.randint(-6, 5), 7), F(r.randint(-2, 8), 11)) for _ in range(9)]
        assert brute(lines) == (regret(lines), fewest(lines))


def test_simultaneous_ties_and_unattainable_convex_combination():
    assert fewest([(3, -1), (-3, 1)]) == 0
    x = compare([(2, -1), (-1, 2)], [{"a"}, {"b"}])
    assert x["fewest"] == 1 and not x["exact"]
    assert x["both"]["better"] == 0 and x["first_weight"] == 0.5
    assert x["min_bps"] == 5000
    assert regret([(0, 1), (1, 0)]) == (F(1, 2), F(1, 2))
    assert fewest([(0, 1), (1, 0)]) == 1


def test_ban_every_better_alternative():
    assert exclusions([]) == 0
    with pytest.raises(ValueError):
        exclusions([set()])
    r = Random(916)
    for _ in range(100):
        groups = [set(r.sample(range(8), r.randint(1, 5))) for _ in range(r.randint(0, 20))]
        expected = next(
            n
            for n in range(9)
            for sample in combinations(range(8), n)
            if all(t.intersection(sample) for t in groups)
        )
        assert exclusions(groups) == expected


def test_product_compensation_both_directions():
    a, b, c, d = "123400", "123500", "123600", "123700"
    data = {a: (1000, GRID, GRID), b: (10, 0, 0), c: (10, GRID, GRID), d: (11, GRID, GRID)}
    summary = objectives(data, [a, b], [(a, c)])
    # The common $1000 cannot alter this comparison. The new $10 position
    # beats the old by its entire value, so a deviation of 0.5 in each suffices.
    assert summary["per_changed_dollar"]["min_bps"] == 5000
    assert summary["amount"]["min_bps"] == round(10000 / 101, 8)
    more = objectives(data, [a, c], [(a, d)])
    assert more["amount"]["both"] == {"better": 1, "exclude": 1}
    assert more["share"]["both"]["better"] == 0
    assert objectives(data, [a, b], []) == {"n": 0}
    with pytest.raises(ValueError, match="swap"):
        objectives(data, [a, b], [(a, b)])
    data[c] = (10, GRID + 1, 0)
    with pytest.raises(ValueError, match="inputs"):
        objectives(data, [a, b], [(a, c)])


def test_strict_menu_uses_earlier_policy_and_control():
    def row(i, b, s, h, c):
        return dict(
            hs=f"99{i:02}11",
            chapter="99",
            family=f"99{i:02}",
            usd=b,
            s=s,
            t=0.3,
            loss=0.5,
            coverage=0.5,
            scores={"control": c},
            prior=h,
            chosen=i == 1,
        )

    rows = [
        row(1, 100, 0.2, 1, 2),
        row(2, 101, 0.21, 1, 2),
        row(3, 100, 0.21, 1, 1),
        row(4, 100, 0.21, 0, 2),
        row(5, 102, 0.2, 1, 2),
        row(6, 100, 0.210000000001, 1, 2),
    ]
    summary, _ = population(rows)
    assert summary["sizes"] == {"near": 4, "tight": 1}
    with pytest.raises(ValueError):
        integer(0.123, 2)
