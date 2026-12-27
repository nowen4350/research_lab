"""Roundoff, missingness, observability and accounting identities."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product

import pytest
from payment_calls import CALLS, NET, judge
from payments import (
    TARGET,
    WORLD,
    compatible,
    compute,
    exposure,
    incidence,
    interval,
    margin,
    run_ratio,
    support,
)
from payments_data import LINES, amount, national

from data.evidence import read


def test_locked_payments():
    results = read(TARGET)
    assert compute(results["inputs"]) == results
    answers = results["decisions"]
    assert len(answers) == 8 and set(answers.values()) == {"pass"}
    assert min(v[0] for v in results["half_million_intervals"].values()) > 0
    assert results["inputs"]["trade"]["audit"]["transposed"] == 94 * 18 * 11
    assert results["certificates"]["global"] == [106859, 26026, 17494, 10639]
    assert sum(len(d) for d in results["trend_net_software_cloud"].values()) == 44


def test_judgments_leave_unidentified_items_open():
    for key in ("world_software", "world_cloud"):

        def blocked(spec, which=key):
            return None if spec == CALLS[which] else (2, 4)

        assert judge(blocked)["doubling_short"] == "open"
    assert judge(lambda _: (-3, 0))["world_software"] == "fail"
    assert judge(lambda _: (0, 1))["world_software"] == "open"
    assert judge(lambda _: (0, 1))["china_below_five"] == "open"


def test_rounding_and_suppression():
    data = read(TARGET)["inputs"]["trade"]
    assert [support(amount(s)) for s in ["(*)", "0", "-3", "(D)", "n.a.", "....."]] == [
        (-1, 1),
        (0, 0),
        (-7, -5),
        None,
        None,
        None,
    ]
    with pytest.raises(ValueError):
        amount("")
    with pytest.raises(ValueError):
        support("0")
    assert interval(data, [NET]) == [2 * 80833 - 4, 2 * 80833 + 4]
    data["amounts"][WORLD]["2025"][LINES.index(44)] = "(D)"
    assert interval(data, [NET]) is None
    assert interval(data, [NET, (-1, *NET[1:])]) == [0, 0]


def test_sharp_two_pool_bounds():
    trials = 0
    for n in range(19):
        for i, j in product(range(n + 1), repeat=2):
            all_splits = [x for x in range(i + 1) if 0 <= j - x <= n - i]
            assert exposure(i, j, n) == [min(all_splits), max(all_splits)]
            trials += 1
    assert trials == 2470
    with pytest.raises(ValueError):
        exposure(3, 5, 4)


def test_every_witness_margin():
    d = read(TARGET)
    ctrl = d["inputs"]["affiliates"]["comparison_margins"]
    for key, x in d["affiliate_constraint"]["witness_tenths"].items():

        def columns(rows):
            return [sum(z) for z in zip(*rows, strict=True)]

        ireland = x["ireland"]
        assert sum(ireland[0][2:]) == (0 if key == "host" else 380260)
        assert all(min(row) >= 0 for row in ireland + x["rest"])
        assert sum(ireland[0] + ireland[1]) == 2413300
        assert compatible(columns(ireland), ctrl["Ireland"])
        for n, name in enumerate(["Software publishers", "Information", "All industries"], start=1):
            v = columns(ireland[:n] + x["rest"][:n])
            assert all(abs(a - 10 * b) <= 4 for a, b in zip(margin(v), ctrl[name], strict=True))
        v = columns(ireland)
        v[0] += 5
        assert not compatible(v, ctrl["Ireland"])


def test_incompatible_margins_fail_closed():
    data = deepcopy(read(TARGET)["inputs"])
    data["affiliates"]["comparison_margins"]["Ireland"][2] += 2
    with pytest.raises(ValueError, match="Irish"):
        compute(data)


def test_loss_and_ownership():
    trials = 0
    for x, m, r, s in product(range(3), repeat=4):
        for dx, dm in product((0, 33, 999, 1000), repeat=2):
            values = [
                incidence([x, m], [r, s], F(a, 4), F(b, 4), dx, dm)
                for a, b in product(range(5), repeat=2)
            ]
            assert min(values) == x * dx - (m + s) * dm
            assert max(values) == (x + r) * dx - m * dm
            trials += len(values)
    assert trials == 32400
    with pytest.raises(ValueError):
        incidence([1, 1], [2, 3], 2, 0, 10, 10)
    assert run_ratio(80833, 6855) == 12.780039
    assert run_ratio(80833, -1) is None


def test_units_and_disagreement():
    d = read(TARGET)
    assert d["accounts"]["national"] == national()
    assert national()["cn_industry_exports_musd"] == 62730
    industry = national()["cn_industry_100m_rmb"]
    assert sum(industry[1:]) == industry[0] == 154831
    assert d["inputs"]["commerce"]["tci"][0] - d["inputs"]["bop"]["tci"][0] == 39511
    assert d["accounts"]["us_growth_pct"]["total"]["implied_quantity"] == 12.21074
    assert d["accounts"]["nonsw_exports_plus_sw_imports_to_tie_musd"] == {
        "SAFE": 5846,
        "MOFCOM": 45227,
    }
