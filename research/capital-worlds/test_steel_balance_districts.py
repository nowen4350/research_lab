"""Independent enumeration of netting and route choices. Preserve denominator and controls."""

import json
from collections import defaultdict
from functools import cache
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_districts import flexible, lower, match, refine

GRID = [("A", 1), ("A", 2), ("B", 1), ("B", 2)]


def results():
    return json.loads(PUBLIC.read_bytes())["later_census"]["codes_and_revisions"][
        "location_check_kg"
    ]


def test_min_and_max_coincidence_against_every_residual_assignment():
    checks = 0
    # Enumerate all residual choices for three cells with each gross side in 0..2.
    for limits in product(range(3), repeat=6):
        pairs = list(zip(limits[:3], limits[3:], strict=True))
        gross = sum(min(a, b) for a, b in pairs)
        by_total = defaultdict(list)
        for r in product(*(range(x + 1) for x in limits)):
            left, right = r[:3], r[3:]
            by_total[sum(left), sum(right)].append(sum(map(min, left, right)))
        for (loss, gain), possible in by_total.items():
            assert min(possible) == lower(pairs, loss, gain)
            assert max(possible) == min(gross, loss, gain)
            checks += 1
    assert checks == 11664


def test_capacity_is_not_a_lower_bound_on_customer_service():
    # Two possible accounting choices give 0 or 2. Neither allocates the material to a user.
    z = refine({("A", 1): (2, 2), ("A", 2): (-2, 0), ("B", 1): (2, 0)}, 2, 2)
    assert z["lower"] == 0 and z["same"] == 2
    # Always netting across districts first can cancel a co-located pair.
    assert z["net_code"] == 0 and z["code"] == 2
    with pytest.raises(ValueError):
        lower([(0, 1)], 1, 1)
    with pytest.raises(ValueError):
        refine({("A", 1): (2, 2)}, 1, 2)


@cache
def exhaustive(left, right):
    if not any(left) or not any(right):
        return 0
    i = next(i for i, x in enumerate(left) if x)
    remaining = left[:i] + (left[i] - 1,) + left[i + 1 :]
    best = exhaustive(remaining, right)
    for j, v in enumerate(right):
        if v and (GRID[i][0] == GRID[j][0] or GRID[i][1] == GRID[j][1]):
            reduced = right[:j] + (v - 1,) + right[j + 1 :]
            best = max(best, 1 + exhaustive(remaining, reduced))
    return best


def test_code_or_location_by_independent_assignment():
    checks = 0
    for limits in product(range(3), repeat=8):
        left, right = limits[:4], limits[4:]
        pairs = {k: (a, b) for k, a, b in zip(GRID, left, right, strict=True)}
        assert flexible(pairs) == exhaustive(left, right)
        checks += 1
    assert checks == 6561


def test_residual_path_can_improve_greedy_assignment():
    # Pairing A1 to A1 first would leave A2 and B1 with nothing in common.
    d = {("A", 1): (5, 5), ("A", 2): (5, 0), ("B", 1): (0, 5)}
    r = refine(d, 10, 10)
    assert r["same"] == r["code"] == r["district"] == 5
    assert r["either"] == 10
    assert flexible({("A", 1): (5, 0), ("B", 2): (0, 5)}) == 0


def test_code_change_without_rerouting():
    positions = {
        ("7210500000", "A"): (11, 0),
        ("7210500020", "A"): (0, 4),
        ("7210500090", "B"): (0, 7),
    }
    assert match(positions, "hs6") == 11
    assert match(positions, "hs6_district") == 4
    assert match(positions, "code") == 0
    assert refine(positions, 11, 11)["either"] == 4


def test_geo_totals_and_overlapping_gains_cannot_be_added():
    r = results()
    assert (r["selected"], r["other"]) == (11, 71)
    assert r["checks"] == dict(
        districts=44,
        monthly_fields=405328,
        annual_fields=87019,
        monthly_controls=83158,
        annual_controls=9685,
    )
    assert r["same_drop_one_pct"] == [8.0521, 10.1292]
    sel = r["by_scope"]["selected"]
    assert (sel["parents"], sel["full"], sel["zero"]) == (222, 32, 90)
    assert (sel["loss"], sel["parent"]) == (238_667_194, 118_160_831)
    assert (sel["lower"], sel["same"]) == (4_164_577, 22_929_079)
    assert sel["parent"] - sel["either"] == 11_912_607
    assert sel["code"] + sel["district"] > sel["parent"] > sel["either"]
    assert sel["code"] - sel["same"] == 66_059_840
    assert sel["gross_fine_matched"] > sel["same"] and sel["gross_fine_loss"] > sel["loss"]


def test_coating_controls_and_transition():
    r = results()["by_scope"]
    for k in ("lower", "same", "district", "code", "either", "parent", "loss"):
        assert r["tinplate"][k] + r["chromium"][k] == r["coatings"][k]
        assert r["other_products"][k] + r["coatings"][k] == r["selected"][k]
    assert r["tinplate"]["code"] == r["tinplate"]["parent"] == 32_100_648
    assert r["coatings"]["same"] == 6_746_342
    assert r["coatings"]["either"] == r["coatings"]["parent"] == 41_458_630
    assert r["outside_chromium_transition"]["same"] == 15_205_432
    assert (
        r["other"]["gross_fine_matched"] * r["selected"]["gross_fine_loss"]
        > r["selected"]["gross_fine_matched"] * r["other"]["gross_fine_loss"]
    )
