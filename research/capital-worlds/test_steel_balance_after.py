"""Direction, coverage and unit falsifiers for the 2026 preliminary report."""

import json
from collections import Counter
from fractions import Fraction as F
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_after import (
    BORDER_2025,
    BORDER_OTHER_2025,
    GROUPS,
    calendar_stress,
    direction,
    envelope,
    overlaps,
    survey_flows,
)
from steel_balance_appendix import CIF, CUSTOMS, DUTY, audit, grouped, money_cells
from steel_balance_census import CONS, WORLD

RESULT = json.loads(PUBLIC.read_bytes())


def test_suppression_never_supplies_a_level():
    t = "\nImports:\nChina... *** *** *** ▼*** ▼*** ▲***\nOther:\nChina... 1 2 3"
    assert direction(t, "Imports", "China", "--+") == "--+"
    for bad in (
        t + t,
        t.replace("▼", "-"),
        t.replace(" ▼", " ▲"),
        t.replace("***", "12", 1),
        t.replace("Imports", "Other"),
    ):
        with pytest.raises(ValueError):
            direction(bad, "Imports", "China", "--+")
    bad = "Table 4.2 Quantity in short tons Source Measure 2023 2024 2025\n"
    bad += "\n".join(f"{name} Quantity 1 1 1" for name in GROUPS)
    with pytest.raises(ValueError, match="Source balance"):
        survey_flows(bad, "4.2")


def test_envelope_over_discrete_market_and_china_changes():
    # Small integer economies. Keep exactly the signs used in the bound.
    shipments = [[12, 14, 21], [35, 40, 45], [47, 54, 66]]
    env = envelope(shipments)
    outcomes = Counter()
    for a, b, c, x, step in product(
        range(57, 70), range(55, 63), range(67, 74), range(2, 12), (F(1, 100), F(1, 2), F(1))
    ):
        z = x + step
        if not (
            b < a < c and a - 47 > b - 54 > c - 66 and 45 * b > 40 * c and x < z and z * a < x * c
        ):
            continue
        assert z - x < env["china_2023_25_gain_below"]
        assert c - z > a - x
        assert c - 21 - a < -env["2025_only_remove_three_vs_2023_loss_above"]
        lo, hi = env["domestic_loss_2023_24_or_2023_25_open"]
        assert lo < a - 47 - b + 54 < hi and lo < a - 47 - c + 66 < hi
        outcomes[(c - z > a) - (c - z < a)] += 1
    assert outcomes[-1] and outcomes[1]


def test_both_signs_after_removing_china_are_feasible():
    # Feasibility witnesses only. Take positive market drops/recoveries from
    # the size of the importer gain, and scan possible China shares of the
    # published three-origin total. No confidential series is estimated.
    data = RESULT["after_closure_short_tons"]["surveys"]
    s, n, i = [data[g]["us_shipments"] for g in GROUPS]
    signs = set()
    for den, cn in product((5, 10, 25, 50), range(1, 10)):
        move = (i[2] - i[1]) // den
        base = i[0] + 4 * n[0] // 5
        a = [base, base - move, base + move]
        us = [v - u for v, u in zip(a, i, strict=True)]
        if not (s[2] < us[2] < us[1] < us[0] < n[0]):
            continue
        x = cn * s[0] // 10
        china = [x, x * 4 // 5, x + 1]
        rest = [v - u for v, u in zip(s, china, strict=True)]

        def up(q, a=a):
            return q[0] * a[1] < q[1] * a[0] and q[1] * a[2] < q[2] * a[1]

        if not (up(s) and up(n) and up(rest) and 0 < rest[0] < rest[1] < rest[2]):
            continue
        assert china[2] * a[0] < china[0] * a[2] and china[1] * a[0] < china[0] * a[1]
        signs.add((a[2] - china[2] > a[0]) - (a[2] - china[2] < a[0]))
    assert {-1, 1} <= signs


@pytest.mark.parametrize("follow_text", [False, True], ids=["table_4_3", "page_4_3"])
def test_joint_stock_and_demand_witnesses(follow_text):
    """Prove ambiguity with exact fractions. No allocation estimates a suppressed cell."""
    r = RESULT["after_closure_short_tons"]
    totals = r["surveys"]
    signs = r["changes_order_2023_25_2023_24_2024_25"]
    s, n, i = [totals[g]["us_shipments"] for g in GROUPS]
    cans = [RESULT["food_million_cans_human_pet_total"]["2023"][-1]]
    cans += [r["if_annual_demand"][y]["published_million_cans"] for y in ("2024", "2025")]
    outcomes = set()
    years = range(3)
    # Stronger conditional test. Force 2025 survey arrivals to be a common
    # fraction of 4.9 by named country. No such condition in the prior years.
    border = BORDER_2025
    assert sum(border.values()) == 357896
    assert totals[GROUPS[1]]["inbound"][2] < BORDER_OTHER_2025
    assert s[2] - border["Taiwan"] - border["Turkey"] - F(3, 2) > 87147
    assert border["China"] + F(1, 2) < 147304
    q0, q1, q2 = totals[GROUPS[0]]["inbound"]
    first = 57 if follow_text else 60
    composition = {"China": (first, 51), "Taiwan": (97 - first, 38), "Turkey": (3, 11)}
    for drop, recovery in product((15, 35), (5, 30, 75)):
        # Arbitrary interior fractions. Vary each independently of the need index.
        base = i[0] + F(4, 5) * n[0]
        a = [base * F(t, 1000) for t in (1000, 1000 - drop, 1000 + recovery)]
        u = [a[j] - i[j] for j in years]
        c = [F(59 * s[0], 100), F(51 * s[1], 100)]
        c.append(c[0] * F(1001, 1000))
        assert 87147 < c[2] < 147304
        tr = [s[j] * F((8, 11, 24)[j], 100) for j in years]
        tw = [s[j] - c[j] - tr[j] for j in years]
        assert tr[2] - tr[0] > tw[2] - tw[0] > c[2] - c[0]
        assert tr[2] / tr[0] > tw[2] / tw[0] > c[2] / c[0]
        assert all(n[j] > u[j] > s[j] for j in years)
        paths = {"market": a, "U.S. shipments Quantity": u}
        # All group inflows and US shipments must still add exactly, with no other flows.
        for g, parts in [
            (GROUPS[0], {"China": c, "Taiwan": tw, "Turkey": tr}),
            (GROUPS[1], {GROUPS[1]: n}),
            (GROUPS[2], {GROUPS[2]: i}),
        ]:
            group = totals[g]
            q = group["us_shipments"]
            parts_and_total = {**parts, g: q}
            inbound = {}
            for name, delivered in parts_and_total.items():
                if name in border:
                    w0, w1 = composition[name]
                    arrivals = [
                        F(q0 * w0, 100),
                        F(q1 * w1, 100),
                        F(q2 * border[name], sum(border.values())),
                    ]
                    assert arrivals[-1] < border[name]
                else:
                    arrivals = group["inbound"]
                # Leave positive 2023 closing stocks. Back out opening stocks and
                # carry each surplus forward. Apply the same rule to the totals.
                stock = [F(delivered[0], 10)]
                assert stock[0] + delivered[0] > arrivals[0]
                for j in (1, 2):
                    stock.append(stock[-1] + arrivals[j] - delivered[j])
                assert min(stock) > 0
                assert 0 < arrivals[0] < arrivals[1] < arrivals[2]
                inbound[name] = arrivals
                paths[name + " shipments"] = delivered
                paths[name + " inventory"] = stock
                paths[name + " share"] = [delivered[j] / a[j] for j in years]
            for j in years:
                assert sum(inbound[name][j] for name in parts) == group["inbound"][j]
                assert (
                    sum(paths[name + " inventory"][j] for name in parts)
                    == paths[g + " inventory"][j]
                )
            if g == GROUPS[0]:
                total = totals[GROUPS[2]]["inbound"]
                for name in parts:
                    shares = [inbound[name][j] / total[j] for j in years]
                    if name == "China":
                        assert shares[1] < min(shares[0], shares[2])
                        assert (shares[2] - shares[0]) * (1 if follow_text else -1) > 0
                    else:
                        assert shares[0] < shares[1] < shares[2]
                for name in ("China", "Taiwan"):
                    trm, other = inbound["Turkey"], inbound[name]
                    assert trm[2] / trm[0] > other[2] / other[0]
                    assert trm[2] - trm[0] > other[2] - other[0]
        # Close mill balances too. Output plus opening stock pays both deliveries
        # and exports, with capacity falling by more than half and utilization rising.
        x = [u[0] * F(k, 100) for k in (1, 3, 2)]
        k = [u[0] * F(t, 100) for t in (10, 10, 9, 11)]
        p = [u[j] + x[j] + k[j + 1] - k[j] for j in years]
        utilization = [F(t, 100) for t in (50, 65, 80)]
        capacity = [p[j] / utilization[j] for j in years]
        assert capacity[0] > 2 * capacity[2] > 0
        ratios = [k[j + 1] / (u[j] + x[j]) for j in years]
        assert ratios[0] < ratios[1] < ratios[2]
        paths["Export shipments Quantity"] = x
        paths["Export shipments Ending inventory quantity"] = k[1:]
        paths["U.S. producers' Production quantity"] = p
        paths["U.S. producers' Capacity utilization (fn1)"] = utilization
        paths["U.S. producers' Practical capacity quantity"] = capacity
        assert paths.keys() == signs.keys()
        for name, values in paths.items():
            assert min(values) > 0
            for sign, (b, e) in zip(signs[name], ((0, 2), (0, 1), (1, 2)), strict=True):
                assert (values[e] - values[b]) * (1 if sign == "+" else -1) > 0
        need = [a[0] * t / cans[0] for t in cans]
        differences = (a[1] - need[1], a[2] - need[2], a[2] - c[2] - need[2])
        assert all(differences)
        outcomes.add(tuple(d > 0 for d in differences))
    assert outcomes == {
        (early, full, removed)
        for early, full, removed in product((False, True), repeat=3)
        if not removed or full
    }


def test_calendar_stress_can_change_the_sign():
    r = RESULT["after_closure_short_tons"]
    d = r["if_annual_demand"]
    a = d["2024"]["if_only_uniform_weirton_loss"]
    assert a["vs_flat_2023"] == -2933 and a["vs_2023_per_food_can"] == [36730, 59875]
    toy = calendar_stress(r["surveys"], 300000, {i: (1, 1) for i in (2023, 2024, 2025)})
    assert toy["2024"]["if_only_uniform_weirton_loss"]["vs_2023_per_food_can"] == [-2934, -2932]
    assert r["bounds"]["china_2023_25_gain_below"] == 24377
    assert r["surveys"][GROUPS[2]]["unallocated"] == [-82375, 30051, 57054]


def test_nonadditive_purchase_and_price_counts():
    assert overlaps([[1, 1, 0]] * 3, [3, 3, 0])["source_only"]["multiple"] == [0, 0]
    with pytest.raises(ValueError):
        overlaps([[1, 1, 0]] * 3, [3, 2, 0])
    r = RESULT["after_closure_short_tons"]["purchasers"]
    assert r["overlap"]["source_only"] == {
        "only_china": [0, 1],
        "all_three": [1, 4],
        "multiple": [5, 8],
    }
    assert r["overlap"]["nested_prices"] == {
        "only_china": [0, 1],
        "all_three": [2, 4],
        "multiple": [5, 7],
    }
    assert r["above_subject_us_deliveries"] == 24881


def test_money_control_must_use_the_same_rows_and_complete_measures():
    key = (("d", "x"),)
    q = {key: (202301, "code", WORLD)}
    line = {"d": "x", CIF: "502", DUTY: "10", CUSTOMS: "440"}
    doc = dict(
        totalNodes=1, data=[line], totalPages=1, totalRows=9, totalVerticalPages=0, message=None
    )
    assert money_cells(doc, q)[*q[key], DUTY] == 10
    for bad in ({"d": "y"}, {DUTY: "-1"}, {CIF: ""}, {"new": "measure"}):
        with pytest.raises(ValueError):
            money_cells({**doc, "data": [{**line, **bad}]}, q)


def test_legacy_split_is_separate_from_measuring_a_different_unit():
    physical = grouped(
        {
            (202001, "7210500000", WORLD, CONS): 9000,
            (202001, "7210500000", "China", CONS): 7000,
            (202001, "7210120000", WORLD, CONS): 1000,
            (202001, "7210120000", "Taiwan", CONS): 700,
        }
    )
    assert physical[2020, 1, 1, "linked", CONS] == 2300
    assert physical[2020, 1, 0, "eight", CONS] == 700
    k = (2020, 1, 0, "eight")
    straight = audit({(2020, 1): [5]}, physical, Counter({(*k, CIF): 4000, (*k, DUTY): 1000}))
    assert straight["candidates"]["cif_plus_duty_thousand_usd"]["matches"] == 1
    assert straight["candidates"]["short_tons"]["matches"] == 0
    assert physical[k + (CONS,)] == 700


def test_annual_controls_and_appendix_falsifier():
    r = RESULT["appendix_units"]
    assert r["monthly_fields"] == [2532, 3798]
    a = r["integer_comparisons"]
    assert a["cells"] == 75 and sum(a["cif_duty_exact_by_year"].values()) == 51
    hit = a["candidates"]["cif_plus_duty_thousand_usd"]
    assert hit["by_column"] == [21, 15, 15] and hit["to_2022"] == 36
    for k in ("short_tons", "short_tons_linked", "metric_tons", "cif_thousand_usd"):
        assert a["candidates"][k]["within_one"] == 0
    q = r["subject_kg"]
    assert q["linked"]["2021"] - q["eight"]["2021"] == 33582963
    assert q["eight"]["2024"] == q["linked"]["2024"]
    for k in ("standard", "original_monthly_finals", "linked"):
        assert F(q[k]["2024"], q[k]["2021"]) < 1 < F(q[k]["2025"], q[k]["2021"])
    assert r["subject_pct_change_2024_2025_vs_2021"]["linked"] == [-0.392, 62.325]
