"""Independent primal, household, labor, trade-flow and archive checks."""

import json
import subprocess
from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from math import isclose, sqrt
from random import Random

import pytest
from incidence import (
    EVIDENCE,
    HERE,
    RESULTS,
    Country,
    Economy,
    budgets,
    cost_boundary,
    results,
    solve,
    verify,
    verify_sources,
)
from service_trade import scale


def utility(x, y, sigma):
    if sigma == 1:
        return 2 * sqrt(x * y)
    rho = 1 - 1 / sigma
    return 2 * ((x**rho + y**rho) / 2) ** (1 / rho)


def test_report():
    actual = results()
    assert actual == json.loads(RESULTS.read_bytes())
    assert len(actual["cases"]) == 13
    assert len(actual["spending"]) == 5
    assert len(actual["countries"]) == 2


def test_worker_and_owner_purchases():
    cases = results()["cases"]
    for name in ("initial", "slots", "labor", "two_slots"):
        row = cases[name]
        x, y = row["worker_X"], row["worker_Y"]
        assert row["price"] * x == pytest.approx(y)
        assert utility(x, y, 1) == pytest.approx(row["workers"])
        assert utility(row["X"] - x, row["Y"] - y, 1) == pytest.approx(row["owners"])
    assert cases["slots"]["worker_X"] > cases["initial"]["worker_X"]
    assert cases["slots"]["worker_Y"] < cases["initial"]["worker_Y"]


def test_clearing_and_primal_demand():
    count = 0
    for a, t, h, expansion, sigma, b, floor in product(
        (0.05, 0.2, 0.5, 0.9, 1),
        (0, 0.001, 0.35, 0.6, 1, 1.2),
        (1.1, 2, 5, 21),
        (0, 0.5, 10),
        (0.25, 0.5, 1, 2, 4),
        (0.1, 0.35),
        (0, 0.6),
    ):
        e = Economy(a, t, h, expansion, sigma, b, floor)
        r = solve(e)
        assert isclose(r.consumption, utility(r.x, r.y, sigma))
        assert r.idle == 0 or floor > b
        if floor <= b:
            assert r.consumption >= 2 - 1e-9
        if t > r.wage:
            assert r.assisted == pytest.approx(0, abs=1e-10) or isclose(t, r.wage)
        for budget in (r.payroll, 1 + r.slot_income):
            # Deviate from the household optimum at market prices.
            for share in (0.1, 0.25, 0.5, 0.75, 0.9):
                u = utility(share * budget / r.price, (1 - share) * budget, sigma)
                assert u <= budget / r.index + 1e-9
        count += 1
    assert count == 7200


def test_mobile_against_independent_assignments():
    # Divide time between old, assisted and fallback jobs. Test feasible deviations
    # without imposing the solver's technology choice or any market price.
    cases = tried = 0
    for a, t, h, expansion, sigma in product(
        (0.1, 0.2, 0.5), (0.001, 0.35, 0.6), (1.1, 2, 5.1), (0, 1), (0.5, 1, 2)
    ):
        e = Economy(a, t, h, expansion, sigma)
        r = solve(e)
        for i in range(21):
            for j in range(21 - i):
                old, assisted = i / 20, j / (20 * a)
                x = old + assisted
                if not x or (not expansion and x > h):
                    continue
                build = max(0, x - h) ** 2 / (2 * expansion) if expansion else 0
                y = 1 + 0.35 * (20 - i - j) / 20 - t * (1 - a) * assisted - build
                if y > 0:
                    assert utility(x, y, sigma) <= r.consumption + 1e-9
                    tried += 1
        cases += 1
    assert cases == 162
    assert tried == 24771


def test_prior_ces_convention():
    # The earlier study normalized Y to one and world utility to one at X=Y=1.
    for sigma in (Q(1, 3), Q(1, 2), Q(1), Q(2), Q(4)):
        for h in (1.5, 4.9, 5.1):
            r = solve(Economy(slots=h, sigma=float(sigma)))
            price, world, *_ = scale(Q(1, 2), Q(1, 2), Q(r.x) / Q(r.y), sigma)
            assert round(r.price * 1e6) == price
            assert round(r.consumption / (2 * r.y) * 1e6) == world


def test_joint_scarcity_and_its_neighborhood():
    for i in range(101):
        r = solve(Economy(slots=5), i / 100)
        assert (r.x, r.y, r.price) == pytest.approx((5, 0.996, 0.1992))
        assert r.wage == pytest.approx(0.35 + 0.642 * i / 100)
        assert r.slot_income == pytest.approx(0.642 * (1 - i / 100))
    for gap in (0.1, 0.001, 1e-7):
        left, right = [solve(Economy(slots=h)) for h in (5 - gap, 5 + gap)]
        assert left.workers < 1 < right.workers
        assert left.owners > right.owners > 1
    slow, fast = [solve(Economy(slots=4.9, expansion=k)) for k in (0.5, 1)]
    assert slow.workers < 1 < fast.workers and 4.9 < slow.x < fast.x
    assert fast.building == pytest.approx(0.005)
    assert fast.slot_income == pytest.approx(0.495)


def test_small_consumption_and_almost_fixed_capacity():
    # With gross substitutes the residual physical consumption can be tiny.
    e = Economy(human=0.01, cost=0.019, slots=100, sigma=8, outside=0.94)
    r = solve(e)
    assert 0 < r.y < 1e-9
    assert r.price == pytest.approx(e.run + e.human * e.outside, abs=1e-14)
    assert r.rent == 0
    # The limiting rent is positive even when the expansion quantity rounds to zero.
    fixed = solve(Economy(slots=4.9))
    almost = solve(Economy(slots=4.9, expansion=1e-16))
    assert almost.rent == pytest.approx(fixed.rent)
    assert almost.building > 0


def test_continuous_stresses():
    rng = Random(42)
    for _ in range(25_000):
        a = rng.uniform(0.01, 0.99)
        cost = rng.choice([0, 0.001, 10 ** rng.uniform(-3, 0.1)])
        b = rng.uniform(0.005, 0.995)
        floor = rng.choice([0, rng.uniform(0, 0.98)])
        h = rng.choice([1 / a, rng.uniform(1.001, 18)])
        expansion = rng.choice([0, 10 ** rng.uniform(-6, 3)])
        sigma = 10 ** rng.uniform(-1.2, 0.9)
        r = solve(Economy(a, cost, h, expansion, sigma, b, floor))
        if b >= floor:
            # The initial allocation remains feasible with competitive reallocation.
            assert r.consumption >= 2 - 1e-9 and r.idle == 0
        assert isclose(r.consumption, utility(r.x, r.y, sigma), rel_tol=1e-8)


def test_fallback_and_portfolio_boundaries():
    e = Economy(slots=4.9)
    r = solve(e)
    summary = results()
    assert 0.45 < summary["outside_for_wage_parity"] < 0.46
    assert 0.08 < summary["assets_for_worker_parity"] < 0.09
    for sign in (-1, 1):
        b = summary["outside_for_wage_parity"] + sign * 1e-6
        changed = solve(replace(e, outside=b))
        assert changed.x == e.slots and sign * (changed.workers - 1) > 0
        fraction = summary["assets_for_worker_parity"] + sign * 1e-6
        after = r.workers + fraction * r.owners
        assert sign * (after - (1 + fraction)) > 0


def test_execution_threshold_and_old_technique():
    threshold = cost_boundary(0.2)
    assert 0.078 < threshold < 0.079
    for t in (0.078, threshold, 0.079):
        r = solve(Economy(cost=t))
        assert r.x == 5 and r.idle == r.moved == 0
        assert r.workers == pytest.approx((1 - 8 * t) / sqrt(0.2 - 0.8 * t))
        assert (r.workers > 1) == (t < threshold) or isclose(r.workers, 1)
    mixed = solve(Economy(cost=0.6))
    assert (mixed.assisted, mixed.old, mixed.wage, mixed.y) == pytest.approx(
        (5 / 12, 11 / 12, 0.6, 0.8)
    )
    assert solve(Economy(cost=1.1)) == solve(Economy(human=1))


def test_earnings_and_employed_wages_differ():
    r = solve(Economy(sigma=0.5, floor=0.6))
    assert r.x == pytest.approx(1 / (0.0008 + sqrt(0.1208)))
    assert r.moved == 0 and r.idle == pytest.approx(1 - 0.2 * r.x)
    assert r.workers < 1 < r.wage / r.index
    assert r.workers == pytest.approx((1 - r.idle) * r.wage / r.index)
    with pytest.raises(ArithmeticError):
        verify(Economy(sigma=0.5, floor=0.6), replace(r, idle=0))


def test_tax_and_spending():
    e = Economy(slots=4.9)
    r = solve(e)
    tax = (1 - r.workers) / r.owners
    for rate in (0, tax, 0.5, 1):
        same = budgets(e, 0.5, rate)
        assert same["price"] == pytest.approx(r.price)
        assert same["workers"] == pytest.approx(r.workers + rate * r.owners)
        assert same["owners"] == pytest.approx((1 - rate) * r.owners)
    assert budgets(e, 0.5, tax)["workers"] == pytest.approx(1)
    assert budgets(e, 0.4, tax)["workers"] < 1
    assert budgets(e, 0.58)["workers"] < 1 < budgets(e, 0.59)["workers"]
    with pytest.raises(ValueError, match="do not bind"):
        budgets(replace(e, cost=0.04), 0.9)


def test_trade_from_physical_flows():
    n = 0
    for e in (
        Economy(),
        Economy(slots=2),
        Economy(slots=4.9, expansion=1),
        Economy(sigma=0.5, floor=0.6),
    ):
        r = solve(e)
        for s, g, v, u, z in product((0, 0.5, 1), repeat=5):
            c = Country(s, g, v, u, z)
            home, away = c.account(r), c.partner().account(r)
            assert home["net_exports"] == pytest.approx(-away["net_exports"])
            assert home["real_income"] + away["real_income"] == pytest.approx(r.consumption)
            absorption = home["real_income"] / r.consumption
            # Assemble X in proportion to the labor force. Trade slots and Y separately.
            x_trade = r.price * (s - absorption) * r.x
            slots_trade = (v - s) * r.rent * r.x
            y_trade = g + s * (e.outside * r.moved - e.run * r.assisted)
            y_trade -= v * r.building + absorption * r.y
            assert x_trade + slots_trade + y_trade == pytest.approx(home["net_exports"])
            n += 1
    assert n == 972


def test_incidence_and_trade_cross_at_different_ownership_shares():
    r = solve(Economy(slots=2))
    us = Country(0.8, 0.5, 0.5, 0.1, 0.1)
    assert us.account(r)["owner_base"] < us.account(r)["worker_gap"]
    for field, key, direction in [
        ("change", "slot_right_for_income_parity", 1),
        ("net_exports", "slot_right_for_balanced_trade", -1),
    ]:
        threshold = results()[key]
        left, right = [replace(us, slot_right=threshold + d) for d in (-1e-6, 1e-6)]
        assert direction * left.account(r)[field] < 0 < direction * right.account(r)[field]


def test_private_paths_and_corruption(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    sources = json.loads(EVIDENCE.read_bytes())
    paths = [".local/" + doc["path"] for doc in sources["documents"].values()]
    found = subprocess.check_output(["git", "check-ignore", *paths], cwd=tmp_path, text=True)
    assert len(paths) == 3 and found.splitlines() == paths
    for path in paths:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(b"damaged")
    with pytest.raises(ValueError, match="Changed input"):
        verify_sources(tmp_path / ".local")


def test_invalid_inputs():
    for kw in (
        {"human": 0},
        {"slots": 0.9},
        {"cost": -1},
        {"sigma": float("nan")},
        {"expansion": -1},
        {"floor": 1},
    ):
        with pytest.raises(ValueError):
            Economy(**kw)
    with pytest.raises(ValueError):
        Country(1.1, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        solve(Economy(), -1)
