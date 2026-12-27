"""Independent checks of the physical calculations and the age comparison."""

from itertools import combinations_with_replacement, product

import pytest
from fleet import LEDGER, observed
from vintage import (
    RESULT,
    age_counts,
    age_tests,
    bounds,
    build,
    home_interval,
    need,
    purchase,
)

from data.evidence import read


def test_order_integer_minimum():
    n = 0
    for q, s, h in product(range(20), range(20), range(1, 11)):
        assert need(q, s, h) == next(x for x in range(q + 1) if s + h * x >= q)
        n += 1
    assert n == 4000
    for bad in ((-1, 0, 1), (1, False, 1), (1, 0, 0), (0, 0, 0.5)):
        with pytest.raises(ValueError):
            need(*bad)
    with pytest.raises(ValueError):
        purchase(12, 3, 2)


def test_deployment_by_machine():
    n = 0
    for new, recent, total in combinations_with_replacement(range(1, 10), 3):
        for target, gain, legacy in product((1000, 1065, 1150), (0, 200), (0, 100, 200)):
            survivors = sum(1000 + (gain if i < recent else legacy) for i in range(new, total))
            expected = next(
                q for q in range(2 * total + 1) if survivors + (1000 + gain) * q >= target * total
            )
            assert (
                purchase(total, new, recent, target=target, gain=gain, old_gain=legacy) == expected
            )
            n += 1
    assert n == 2970


def test_prefixes_equivalent_to_all_declining_profiles():
    fleets = [z for z in product(range(3), repeat=3) if sum(z)]
    profiles = [w[::-1] for w in combinations_with_replacement(range(4), 3)]

    def service(x, w):
        return sum(a * b for a, b in zip(x, w, strict=True))

    pairs = 0
    for x, y in product(fleets, repeat=2):
        left = all(sum(x[:i]) * sum(y) >= sum(y[:i]) * sum(x) for i in (1, 2))
        comparisons = [service(x, w) * sum(y) >= service(y, w) * sum(x) for w in profiles]
        assert left == all(comparisons)
        pairs += len(comparisons)
    assert pairs == 13520


def test_all_rounding_corners_country_by_country():
    d = read(RESULT)
    n = 0
    for c, v in age_counts(d["observed"]).items():
        for offsets in product((-500, 500), repeat=9):
            x = v[:3] + [k + offset for k, offset in zip(v[3:], offsets, strict=True)]
            for i in range(1, 13):
                a, b = bounds(v, i)
                assert a <= sum(x[:i]) <= b
            assert (purchase(sum(x), x[0], sum(x[:3])) < x[0]) == (c == "CN")
            assert (purchase(sum(x), x[0], sum(x[:6]), gain=0, old_gain=200) < x[0]) == (c == "US")
            n += 1
    assert n == 1024
    ages = age_counts(d["observed"])
    with pytest.raises(ValueError, match="cross-products"):
        age_tests({"US": ages["CN"], "CN": ages["US"]})


def test_simultaneous_supplier_limits():
    for t in (3000, 3001, 3300, 3800, 3999, 4200, 4982):
        feasible = [d for d in range(t + 1) if abs(d - 3000) <= 500 and abs(t - d - 1000) <= 500]
        assert home_interval(t, 3, 1) == [min(feasible), max(feasible)]
    with pytest.raises(ValueError):
        home_interval(5001, 3, 1)
    x = read(RESULT)["eligibility"]
    c, u = 2344856, 408467
    q = x["match_us"]
    s = x["supply_target"]
    assert (q - 1) * u < 110183 * c <= q * u
    assert (s - 1) * 200 < 65 * c <= s * 200
    assert 354226 + x["surviving_recent"][1] < s
    assert 354226 + x["surviving_recent"][0] > q
    assert min(x["all_new_eligible_orders"]) > 354226


def test_damaged_chart():
    docs = read(LEDGER)["documents"]
    panel = next(
        p
        for p in docs["slides.pdf"]["panels"]
        if p["units"] == "2015–25 thousands" and "US" in p["series"]
    )
    panel["series"]["US"][0] += 1
    with pytest.raises(ValueError, match="in common"):
        observed(docs)


def test_measures_and_reversals():
    d = build(observed(read(LEDGER)["documents"]))
    assert d == read(RESULT)
    q = d["comparison"]
    assert q["density_ratio"] < 1 < q["stock_ratio"] < q["addition_ratio"]
    assert all(row["ratio_if_all_unknown_us_auto"] > 1 for row in q["auto"])
    assert (
        q["implied_prior_rate_interval"][0]
        < q["census_both"]
        < q["implied_prior_rate_interval"][1]
        < q["census_legal_entities"]
    )
    z = d["supply_share_pct"]
    assert all(z[str(k)][0] > 50 for k in range(1, 4))
    assert all(z[str(k)][1] < 50 for k in range(4, 13))
    for k, x in d["retirement_sensitivity"]["US"].items():
        assert x["direction"] == (["up"] * 2 if int(k) >= 10 else ["down"] * 2)
    assert all(
        v["direction"] == ["down", "down"] for v in d["retirement_sensitivity"]["CN"].values()
    )
    for story in d["scenarios"].values():
        assert story["higher_use_no_gain"] > max(v["higher_use"] for v in story["cases"].values())
    assert d["minimum_deployment_pct"]["CN"] < 100 < d["minimum_deployment_pct"]["US"]
