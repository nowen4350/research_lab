"""Explicit scientific exercise, outside ordinary pytest discovery."""

import numpy as np
import pytest
from objection_game import equilibrium, objective, pivotal
from objection_lock import fp
from scipy.special import expit


@pytest.mark.parametrize("gain", [0.0, 1.3, 2.0])
def test_implicit_gradient(gain):
    rng = np.random.default_rng(232)
    n = 47
    x = rng.normal(size=(3 * n, 12))
    x[:, :3] = np.tile(np.eye(3), (n, 1))
    y = rng.integers(0, 2, size=(n, 3))
    b = rng.normal(size=12)
    offset = -np.log1p(rng.random((n, 3)))

    def f(z):
        return objective(z, x, y, gain, offset)

    cost, grad = f(b)
    assert cost > 0
    for e, g in zip(1e-5 * np.eye(12), grad, strict=True):
        assert (f(b + e)[0] - f(b - e)[0]) / 2e-5 == pytest.approx(g, abs=1e-6)


def test_equilibrium_response_order():
    rng = np.random.default_rng(708)
    z = np.concatenate((rng.normal(size=(400, 3)) * 6, np.zeros((1, 3))))
    u, p, err = equilibrium(z, 2)
    assert err < 1e-12
    assert np.max(np.abs(expit(z + 2 * (pivotal(p) - 1)) - p)) < 1e-12
    assert np.all(p <= expit(z) + 1e-15)
    np.testing.assert_allclose(u[-1], u[-1, 0])
    dev = z.copy()
    dev[:, 1] += 0.3
    _, q, _ = equilibrium(dev, 2)
    assert np.all(q[:, 1] >= p[:, 1] - 1e-10)
    assert np.all(q[:, 0] <= p[:, 0] + 1e-10)
    assert np.all(q[:, 2] <= p[:, 2] + 1e-10)
    with pytest.raises(ValueError):
        equilibrium(z, 3)


def test_committed_array_order():
    a = np.array([[1, 0, 2], [0, 3, 0]], dtype=float)
    assert fp(a) != fp(a[::-1]) != fp(a.ravel())
    assert fp(a) == fp(a.astype(">f8"))


def test_reversal_score_gradient_and_intercepts():
    from objection_contrast import oracle
    from objection_extension import objective as later

    rng = np.random.default_rng(410)
    x = rng.normal(size=(360, 8))
    x[:, :3] = np.tile(np.eye(3), (120, 1))
    theta = rng.normal(size=x.shape[1])
    offset = rng.normal(size=(120, 3))
    y = rng.integers(0, 2, size=offset.shape)
    y[:, 0] = 0
    _, grad = later(theta, x, y, 2, offset)
    for e, g in zip(np.eye(len(theta)) * 1e-5, grad, strict=True):
        args = (x, y, 2, offset)
        delta = later(theta + e, *args)[0] - later(theta - e, *args)[0]
        assert delta / 2e-5 == pytest.approx(g, abs=1e-6)
    q = oracle(y, expit(offset))
    np.testing.assert_allclose(q.sum(axis=0), y.sum(axis=0))
    assert not np.any(q[:, 0])
    for j in (1, 2):
        np.testing.assert_array_equal(q[:, j].argsort(), offset[:, j].argsort())


def test_partition_lp_against_assignments():
    from dataclasses import replace
    from datetime import timedelta

    from objection_primal import direct
    from objection_quarters import timing_limits
    from objection_supply import AK, US
    from test_objection_supply import order

    targets = {
        2018: ([2784, 2841, 2933], [5626, 8558]),
        2019: ([3075, 2984, 2783], [6059, 8842]),
    }
    rng = np.random.default_rng(232)
    for n in [3, 5, 7]:
        loans = [order(1, 7e6)]
        for j in range(n):
            base = order(2 + j, float(rng.uniform(5e4, 1e6)), buyer="ANOTHER")
            labs = US + AK
            sites = tuple(labs[k] for k in rng.choice(len(labs), size=3, replace=False))
            req = replace(base.req, day=base.req.day + timedelta(days=int(rng.integers(-80, 80))))
            loans.append(replace(base, req=req, sites=sites))
        sharp = timing_limits(loans, targets, priority=True)
        assert sharp["max_primal_dual_residual"] < 1e-6
        low, high = sharp["service_ratio_range"]
        assert 0 <= low <= high
        assert direct(loans, targets)["ratio"] == pytest.approx(high, abs=1e-8)
        for f in (1, 0.75):
            lo, hi = sharp["priority"]["pro_rata"][f"other_ratio_{f:g}"]
            assert lo is None or lo <= hi
            assert direct(loans, targets, True, f)["ratio"] == pytest.approx(hi, abs=1e-8)
        unconstrained = timing_limits(loans, None)
        a, b = unconstrained["service_ratio_range"]
        assert a <= low + 1e-8 and b >= high - 1e-8
    with pytest.raises(ValueError, match="infeasible"):
        timing_limits(loans, targets, tolerance=0)


def test_neighborhood_compression_matches_subsets():
    from datetime import date, timedelta
    from itertools import combinations

    from objection_flow import Lot
    from objection_quarters import inequalities
    from objection_supply import NET

    day = date(2018, 5, 21)
    slots = [(k, day, day + timedelta(days=1), 1) for k in "ABC"]
    jobs = [
        Lot(day, day + timedelta(days=1), tuple(v), i * 1000 * NET)
        for i, v in enumerate(("A", "AB", "A", "BC", "C", "ABC"), 1)
    ]
    n, rows, sums = inequalities(jobs, slots)
    assert n == 5
    exact = {}
    for i in range(1, len(jobs) + 1):
        for items in combinations(jobs, i):
            coverage = set().union(*(j.plants for j in items))
            key = tuple(int(p in coverage) for p in "ABC")
            exact[key] = max(exact.get(key, 0), sum(j.demand for j in items) / 1000 / NET)
    for row, qty in zip(rows, sums, strict=True):
        assert exact.pop(tuple(row)) == pytest.approx(qty)
    assert not exact


def test_minimum_reassignment_matches_network_cut():
    from datetime import date, timedelta

    from objection_flow import Lot, Rate, compress
    from objection_witness import switch

    d = date(2018, 4, 2)
    t = d + timedelta(days=1)
    p = compress(
        [Lot(d, t, ("x",), 400), Lot(d, t, ("y",), 600)],
        [Rate("x", d, t, 150), Rate("y", d, t, 600)],
    )
    same = switch(p, 300)
    assert same["shift_t"] == 0
    exchange = switch(p, 500)
    assert exchange["shift_t"] == 50
    assert exchange["certified_gap_t"] == 50
    assert exchange["direct_pro_rata_service_t"] == 450
    assert switch(p, 800)["shift_t"] is None


def test_single_demands_need_not_compose():
    from dataclasses import replace

    from objection_witness import opposing, same_operations, smooth
    from test_objection_supply import order

    targets = {
        2018: ([2784, 2841, 2933], [5626, 8558]),
        2019: ([3075, 2984, 2783], [6059, 8842]),
    }
    items = [order(i, 1e6) for i in range(8)]
    restricted = [replace(v, sites=("gary",)) if i < 6 else v for i, v in enumerate(items)]
    case = opposing(items, restricted, targets)
    assert case["margin"] > 0
    assert case["narrow"]["full_single_ok"] == len(items)
    assert case["broad"]["common_ratio"] > 1 > case["narrow"]["common_ratio"]
    with pytest.raises(ValueError, match="remove routes"):
        opposing(restricted, items, targets)
    rates, stats = smooth(targets)
    assert max(t["reported_gap_kt"] for t in stats.values()) < 1e-6
    assert same_operations(items, restricted, rates)["reversal"]


def test_route_intervention_and_worst_status():
    from datetime import date
    from itertools import product
    from types import SimpleNamespace

    from objection_decision import adversary
    from objection_route import MAIN, predict
    from objection_score import loss

    def obs(c):
        return SimpleNamespace(
            day=date(2020, 9, 17), buyer="b", china=True, origins=("CHINA",), code=c, tonnes=4
        )

    large, small = obs("7304390080"), obs("7304390044")
    train = [(large, 3)] * 5 + [(small, 1)] * 4 + [(large, 0)]
    p, joint = predict(train, [large, small])
    np.testing.assert_allclose(p["hierarchy"], joint[:, [1, 3]].sum(axis=1))
    assert p[MAIN][0] == pytest.approx(joint[0, 1] + 0.1 * sum(joint[0, 2:]))
    assert p[MAIN][1] == p["hierarchy"][1]
    assert p[MAIN][0] < p["hierarchy"][0]
    np.testing.assert_allclose(p["q3"], p["hierarchy"])
    a, b = np.array([0.1, 0.8, 0.5]), np.array([0.4, 0.7, 0.25])
    target = adversary(np.array([1.0, 0.0, 0.0]), a, b, np.array([True, False, False]))
    outcomes = [
        (loss(v, a) - loss(v, b)).mean() for v in [(1, *q) for q in product([0, 1], repeat=2)]
    ]
    np.testing.assert_allclose(target, [min(outcomes), max(outcomes)])


def test_renewal_odds_rule():
    from datetime import date
    from types import SimpleNamespace

    from objection_renewal import predict

    obs = SimpleNamespace(
        day=date(2020, 7, 1), buyer="B", china=True, origins=("CHINA",), code="7304390080", tonnes=2
    )
    train = [(obs, "blank", 1), (obs, "match", 0)]
    m = predict(train, [(obs, k) for k in ("match", "cited", "blank")])
    np.testing.assert_allclose(m["detail"], [0.5] * 3)
    np.testing.assert_allclose(m["strict"], [0.2, 0.5, 0.5])
    np.testing.assert_allclose(m["any"], [0.2, 0.2, 0.5])
    np.testing.assert_allclose(m["blanket"], [0.2] * 3)
    assert m["learned"][0] < m["learned"][1] < m["learned"][2]


def test_joint_bounds_against_all_eight_states():
    from itertools import product

    from objection_dependence import conditional, joint
    from scipy.optimize import linprog

    states = np.array(list(product((0, 1), repeat=3)))
    a = np.vstack([np.ones(8), states.T])
    for p in np.random.default_rng(882).random((11, 3)):
        d = joint(p[None, :])
        for n, name in ((2, "multi"), (3, "all")):
            indicator = (states.sum(axis=1) >= n).astype(float)
            for j, sign in enumerate([1, -1]):
                res = linprog(indicator * sign, A_eq=a, b_eq=np.r_[1.0, p], bounds=(0, 1))
                assert res.success and res.fun * sign == pytest.approx(
                    d["possible_" + name + "_means"][j], abs=1e-8
                )
    fixed = conditional(np.array([[1, 0, 1], [1, 1, 1], [1, 0, 1]]), [1] * 3, 13)
    assert fixed["observed"] == fixed["expected"] == 3 and not fixed["two_vary"]
    differing = conditional(np.array([[1, 1, 0], [0, 0, 0]]), [1, 1], 13)
    assert differing["observed"] == 1 and differing["expected"] == 0.5
    assert 0.46 < differing["upper_tail"] < 0.54


def test_ratio_and_shift_independent_parcel_inventory():
    from dataclasses import replace
    from datetime import date

    from objection_cadence import calendar
    from objection_casters import program
    from test_objection_supply import order

    targets = {2018: ([2784, 2841, 2933], [5626, 8558]), 2019: ([3075, 2984, 2783], [6059, 8842])}
    rows = []
    for n, (places, t) in enumerate(
        [(("gary", "granite"), 3e6), (("valley",), 2.5e6), (("granite",), 2.2e6)]
    ):
        x = order(n, t)
        x.form.shipments = 45
        rows.append(replace(x, sites=places, req=replace(x.req, day=date(2018, 5, 17 + n))))
    for alpha in (0.0, 0.5, 1.0):
        a = program(rows, targets, alpha=alpha)
        b = calendar(rows, targets, alpha=alpha, lead=365, parcels=1, network=True)
        assert a["common_ratio"] == pytest.approx(b["ratio"], abs=1e-7)
        assert b["flow_gap_t"] < 1e-5
        m = program(rows, targets, alpha=alpha, kind="mix")
        other = calendar(rows, targets, alpha=alpha, lead=365, parcels=1, free=True)
        assert m["max_t"] == pytest.approx(other["possible_t"], abs=0.002)
        if m["max_t"] > 2.3e6:
            reallocation = program(rows, targets, alpha=alpha, kind="move")
            shift = calendar(rows, targets, alpha=alpha, lead=365, parcels=1, free=True, shift=True)
            assert reallocation["change_t"] == pytest.approx(
                shift["min_tonnes_reassigned"], abs=0.002
            )
    cadence = calendar(rows, targets, network=True)
    assert cadence["flow_gap_t"] < 1e-5 and cadence["ratio"] < b["ratio"]
    with pytest.raises(ValueError):
        calendar(rows, targets, granite_rounding=0.501)
    optimistic = calendar(rows, targets, granite_rounding=-0.49)
    from objection_casters import UNIT

    got = optimistic["annual_bounds_t"]["granite"][1] - cadence["annual_bounds_t"]["granite"][1]
    assert got == pytest.approx(0.49 * UNIT, abs=0.002)
    assert optimistic["ratio"] >= cadence["ratio"]


def test_robust_brackets_and_independent_plant_cut():
    from dataclasses import replace

    from objection_cadence import calendar
    from objection_exchange import INNER, OUTER, RESERVE
    from test_objection_supply import order

    targets = {2018: ([2784, 2841, 2933], [5626, 8558]), 2019: ([3075, 2984, 2783], [6059, 8842])}
    for volume in (200000, 500000, 650000, 700000):
        x = order(1, volume)
        x.form.shipments = 45
        a = replace(x, sites=("valley",))
        b = replace(x, sites=("gary", "granite"), tonnes=1373000 - volume)
        inside, outside = [
            calendar([a, b], targets, bracket=w, call_t=1373000, network=True)
            for w in (INNER, OUTER)
        ]
        assert inside["ratio"] <= outside["ratio"]
        for p, j in ((inside, 19), (outside, 16)):
            assert p["flow_gap_t"] < 1e-5
            assert p["ratio"] * j * volume / 45 <= RESERVE + 0.01
            if volume >= 500000:
                assert p["ratio"] == pytest.approx(RESERVE * 45 / (j * volume), abs=1e-7)
    with pytest.raises(ValueError):
        calendar([a, b], targets, call_t=1373001)
    with pytest.raises(ValueError):
        calendar([a, b], targets, call_t=1373000, valley_rounding=-0.3, granite_rounding=-0.3)


def test_merchant_network_against_independent_linprog():
    from datetime import date, timedelta

    from objection_flow import Lot, Rate
    from objection_reserve import shared
    from scipy.optimize import linprog

    rng = np.random.default_rng(201818)
    first = date(2018, 8, 29)
    sites = ("A", "B", "C")
    days = [first + timedelta(i) for i in range(7)]
    for _ in range(22):
        supply = rng.integers(1, 5, (3, 6))
        rates = [
            Rate(site, days[j], days[j + 1], supply[i, j])
            for i, site in enumerate(sites)
            for j in range(6)
        ]
        jobs = []
        for _i in range(7):
            lo, hi = sorted(rng.choice(7, 2, replace=False))
            jobs.append(
                Lot(
                    days[lo],
                    days[hi],
                    tuple(rng.choice(sites, int(rng.integers(1, 4)), replace=False)),
                    float(rng.uniform(1, 14)),
                )
            )
        cap = rng.integers(3, 18)
        got, err = shared(jobs, rates, cap)
        edges = [
            (i, j, k)
            for i, lot in enumerate(jobs)
            for j, s in enumerate(sites)
            if s in lot.plants
            for k, d in enumerate(days[:-1])
            if lot.start <= d < lot.end
        ]
        limits = [[i == p for i, j, k in edges] for p in range(len(jobs))]
        limits.extend([[(j, k) == (u, v) for i, j, k in edges] for u in range(3) for v in range(6)])
        limits.extend([[days[k].month == m for i, j, k in edges] for m in (8, 9)])
        budget = [lot.demand for lot in jobs] + list(supply.ravel()) + [cap, cap]
        sol = linprog(-np.ones(len(edges)), A_ub=np.array(limits, dtype=float), b_ub=budget)
        assert sol.success and abs(got + sol.fun) < 1e-6 and err < 1e-6


def test_guaranteed_program_against_plant_totals():
    from datetime import date

    from objection_cargo import program, reserve
    from objection_casters import UNIT, capacity, ramp
    from objection_supply import OUTPUT

    targets = {2018: ([2784, 2841, 2933], [5626, 8558]), 2019: ([3075, 2984, 2783], [6059, 8842])}
    start, end = date(2018, 1, 1), date(2019, 1, 1)
    for j, m in ((500000, 100000), (50000, 500000), (310000, 320000)):
        orders = [(start, end, "JAPAN", j), (start, end, "MEXICO", m)]
        lots = reserve(orders, "all")
        for alpha in (0, 0.5, 1):
            slots = capacity(*ramp(lots), alpha)
            spare = {
                s: (sum(q for plant, a, _, q in slots if s == plant and a.year == 2018) - w) * UNIT
                for s, w in OUTPUT[2018].items()
            }
            q = program(lots, targets, alpha=alpha)
            ceiling = min(
                spare["granite"] / j,
                spare["valley"] / m,
                (spare["gary"] + spare["granite"]) / (j + m),
            )
            assert q["ratio"] == pytest.approx(ceiling, abs=1e-8)
            assert q["flow_gap_t"] < 1e-5 and q["residual"] < 1e-6
    with pytest.raises(ValueError):
        program(lots, targets, alpha=2)


def test_restart_pricing_against_enumeration():
    from itertools import product

    from objection_restart import spare

    slots = [
        ("a", 0, True, 3),
        ("b", 0, False, 1),
        ("a", 1, False, 1),
        ("b", 1, True, 2),
        ("b", 1, False, 1),
    ]
    seen = {}
    for values in product(*(range(c + 1) for s, j, i, c in slots)):
        a, b, c, d, e = values
        key = (a + c, b + d + e, a + b, c + d + e)
        seen.setdefault(key, []).append(5 - a - d)
    assert len(seen) > 40
    for (x, y, q, r), rs in seen.items():
        assert spare({"a": x, "b": y}, [q, r], slots) == pytest.approx([min(rs), max(rs)])
    with pytest.raises(ValueError, match="incompatible"):
        spare({"a": 1, "b": 1}, [2, 1], slots)


def test_restart_uniform_placement_between_both_optima():
    from datetime import date

    from objection_restart import budget, smooth

    sites = {2020: {"gary": 6100, "valley": 1900, "lakes": 100, "granite": 1200}}
    periods = {2020: [2100, 2100, 5100]}
    start, end = date(2020, 5, 1), date(2020, 11, 1)
    lo, hi = budget(start, end, sites, periods)
    assert lo < smooth(start, end, periods) < hi
    with pytest.raises(ValueError, match="Window"):
        budget(end, start, sites, periods)


def test_sharp_totals_without_seller_or_request_independence():
    from itertools import product

    from objection_tail import upper_tail
    from scipy.optimize import linprog

    rng = np.random.default_rng(5251)
    for n in range(1, 4):
        marks = np.asarray(list(product((0, 1), repeat=3 * n)), dtype=float)
        counts = (marks.reshape(-1, n, 3).sum(axis=2) == 3).sum(axis=1)
        constraints = np.vstack([np.ones(len(marks)), marks.T])
        for _ in range(6):
            p = rng.uniform(0.48, 1, size=(n, 3))
            lo = np.maximum(p.sum(axis=1) - 2, 0)
            hi = p.min(axis=1)
            for k in range(n + 1):
                for event, forecast in [
                    (counts >= k, upper_tail(hi, k)),
                    (counts <= k, upper_tail(1 - lo, n - k)),
                ]:
                    fit = linprog(
                        -event.astype(float), A_eq=constraints, b_eq=np.r_[1.0, p.ravel()]
                    )
                    assert fit.success
                    assert -fit.fun == pytest.approx(forecast, abs=2e-9)
