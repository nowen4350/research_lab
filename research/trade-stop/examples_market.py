"""Small exact cases and generated checks for the pinned script environment."""

import numpy as np
from certificates import iterate
from compatibility import acceptance
from figaro import Network
from market_allocation import domestic, envelope, shock, world
from mobilize import requirements
from origin_trace import trace
from timing import service_path
from waves import path, prioritize


def network(z, f):
    c, s = z.shape[:2]
    return Network(
        ["US", "CN", "ZZ"], ["C27", "C28"], z, f, np.zeros((c, s, c)), np.zeros((6, c, s))
    )


def miniature():
    z = np.zeros((3, 2, 3, 2))
    z[1, 0, 0, 1] = 10
    z[0, 0, 0, 1] = 10
    f = np.zeros((3, 2, 3, 4))
    f[0, 1, 0, 0] = 100
    f[1, 0, 1, 0] = 60
    f[2, 0, 2, 0] = 20
    return network(z, f)


def tests():
    net = miniature()
    keep = shock(net)
    for objective, answer in [("total", 130), ("common", 90), ("basket", 90)]:
        solved, y = world(net, keep, objective=objective)
        np.testing.assert_allclose((solved.level, y), (answer, 180))
        full, _ = world(net, shock(net, False), objective=objective)
        np.testing.assert_allclose(full.level, y)
    solved, y = domestic(net, keep, "US", shape="basket")
    np.testing.assert_allclose([solved.level, y], [50, 100])
    np.testing.assert_allclose(acceptance(net, keep, "US"), [1, 0.55])
    np.testing.assert_allclose(acceptance(net, keep, "US", floor=0.21), [1, 1])
    levels = service_path(net, keep, "US", cover=1, lag=2, months=7, capacity=1)["aggregate"][
        "periods"
    ]
    np.testing.assert_allclose(levels, [100, 50, 62.5, 75, 87.5, 100, 100])
    # One incoming payment can encounter the same seller again. Count it once.
    a = np.array([[0, 0.4, 0.1], [0.8, 0.2, 0.2], [0.1, 0, 0.3]])
    result, _, _ = trace(a, [0])
    np.testing.assert_allclose(result, [1, 0.5, 2 / 7])
    bypass, _, _ = trace(a, [0], barrier=[1])
    np.testing.assert_allclose(bypass, [1, 0, 1 / 7])
    # A closed nonabsorbing class is not a certified exposure.
    with np.testing.assert_raises(ArithmeticError):
        trace(np.eye(2), [0])
    with np.testing.assert_raises(ValueError):
        trace(2 * np.eye(2), [0])
    with np.testing.assert_raises(ValueError):
        shock(net, interdiction=-0.01)
    with np.testing.assert_raises(ValueError):
        domestic(net, keep, "US", capacity=2, scale=[1, 1])
    with np.testing.assert_raises(ValueError):
        envelope(np.array([[1.0]]), [0], [1], [np.inf])
    opt = envelope(np.array([[2.0, 1.0], [1.0, 2.0]]), [4, 4], [3, 2], [8, 8])
    np.testing.assert_allclose(opt.level, 20 / 3)
    np.testing.assert_allclose(opt.prices, [4 / 3, 1 / 3])
    a = np.array([[0.0, 0.5], [0.5, 0.0]])
    for orders, answer in [([-8, 10], [0, 10]), ([-2, 10], [4, 12]), ([0, 0], [0, 0])]:
        lo, hi = requirements(a, np.array(orders))
        np.testing.assert_allclose(lo, answer, atol=1e-7)
        np.testing.assert_allclose(hi, answer, atol=1e-7)
    with np.testing.assert_raises(ValueError):
        requirements(-a, np.array([1, 1]))
    with np.testing.assert_raises(ValueError):
        requirements(3 * a, np.array([1, 1]))


def geometric():
    z = np.zeros((3, 2, 3, 2))
    z[1, 0, 0, 0] = 2
    z[0, 0, 0, 0] = 18
    f = np.zeros((3, 2, 3, 4))
    f[0, 0, 0, 0] = 82
    f[1, 0, 1, 0] = 8
    f[2, 0, 2, 0] = 10
    net = network(z, f)
    for bank in (True, False):
        fixed = path(net, shock(net), bank=bank)
        for tick in fixed["series"]:
            np.testing.assert_allclose(
                tick["orders_pct"]["US"], 100 * 0.9 ** (tick["round"] - 1), atol=1e-5
            )
    # The old domestic production order is only 18. Honoring it first
    # sustains 90 units gross and 72 final. Redirecting 20 can do better.
    first = path(net, shock(net), priority=1)
    for tick in first["series"]:
        expected = 100 if tick["round"] == 1 else 100 * 72 / 82
        np.testing.assert_allclose(tick["orders_pct"]["US"], expected, atol=1e-5)
        np.testing.assert_allclose(
            tick["mean_to_date_pct"]["US"], expected + (100 - expected) / tick["round"], atol=1e-5
        )
    with np.testing.assert_raises(ValueError):
        path(net, shock(net), priority=2)
    solution, _ = domestic(net, shock(net), "US", shape="aggregate")
    np.testing.assert_allclose(solution.level, 80)
    with np.testing.assert_raises(ValueError):
        path(net, shock(net), rounds=0)


def blocked():
    # US class 0 loses half its input. Class 1 loses a necessary complement.
    # No amount of class 0 sales to class 1 can restore class 1 deliveries.
    z = np.zeros((3, 2, 3, 2))
    z[1, 0, 0, 0] = z[2, 0, 0, 0] = z[1, 1, 0, 1] = 1
    z[0, 0, 0, 1] = 2
    f = np.zeros((3, 2, 3, 4))
    f[0, 0, 0, 0] = f[0, 1, 0, 0] = f[1, 0, 1, 0] = f[2, 0, 2, 0] = 2
    net = network(z, f)
    for priority, expected in [(0, 25), (0.5, 12.5), (1, 0)]:
        rows = path(net, shock(net), rounds=3, priority=priority)["series"]
        assert [r["orders_pct"]["US"] for r in rows] == [100, expected, expected]


def directed():
    lo, hi, _ = iterate([3], [[1]], [5], grid=100)
    assert hi == [250] and lo == [249]
    lo, hi, _ = iterate([4, 0], [[1, 0], [3, 0]], [1, -2], grid=1000)
    assert hi == [334, 0] and lo == [333, 0]
    with np.testing.assert_raises(ValueError):
        iterate([0], [[1]], [1])
    with np.testing.assert_raises(ArithmeticError):
        iterate([1], [[1]], [1], steps=4)
    # Compare against a known exact feasible point, keeping all quantities integral.
    rnd = np.random.default_rng(8745)
    for _ in range(60):
        use = rnd.integers(0, 8, (5, 5))
        target = rnd.integers(1, 100, 5)
        demand = 50 * target - use @ target
        lo, hi, _ = iterate([50] * 5, use.tolist(), demand.tolist(), grid=1_000_000)
        assert all(
            left <= x * 1_000_000 <= right for x, left, right in zip(target, lo, hi, strict=True)
        )


def generated(runs):
    rng = np.random.default_rng(714387)
    for _ in range(runs):
        z = rng.integers(0, 6, (3, 2, 3, 2)).astype(float)
        f = rng.integers(5, 30, (3, 2, 3, 4)).astype(float)
        net = network(z, f)
        a = net.ratios()
        fraction = rng.random(50)
        x, y = rng.integers(0, 25, (2, 50)).astype(float)
        gross = fraction * (x + y)
        for weight in (0, 0.25, 0.5, 1):
            i, j = prioritize(fraction, x, y, weight)
            np.testing.assert_allclose(x * i + y * j, gross, atol=1e-10)
            np.testing.assert_allclose(
                x * i, (1 - weight) * x * fraction + weight * np.minimum(x, gross)
            )
            assert np.all(i >= fraction) and np.all(i <= 1)
            assert np.all(j <= fraction) and np.all(j >= 0)
        mass, _, _ = trace(a, slice(2, 4))
        transition = a.T.copy()
        transition[2:4] = 0
        exact = np.linalg.solve(np.eye(6) - transition, [0.0, 0.0, 1.0, 1.0, 0.0, 0.0])
        np.testing.assert_allclose(mass, exact, atol=1e-10)
        baseline_flow = path(net, shock(net, False), rounds=6)
        for tick in baseline_flow["series"]:
            assert set(tick["orders_pct"].values()) == {100}
        direct = shock(net)
        worse = shock(net, interdiction=0.4, withhold=0.3)
        for keep in (direct, worse):
            strict = path(net, keep, rounds=6)
            flexible = path(net, keep, rounds=6, bank=True)
            for row, alt in zip(strict["series"], flexible["series"], strict=True):
                for region in ("US", "CN", "all"):
                    assert 0 <= row["orders_pct"][region] <= alt["orders_pct"][region] <= 100
        assert np.all(direct >= worse)
        assert np.all(acceptance(net, direct, "US") >= acceptance(net, worse, "US"))
        baseline = world(net, shock(net, False), objective="basket")[0].level
        np.testing.assert_allclose(baseline, net.demand.sum())
        outcomes = []
        for keep in (direct, worse):
            scores = [world(net, keep, objective=o)[0].level for o in ("total", "common", "basket")]
            assert scores[0] + 1e-6 >= scores[1] and scores[1] + 1e-6 >= scores[2]
            outcomes.append(np.array(scores))
        assert np.all(outcomes[0] + 1e-6 >= outcomes[1])


def check():
    if not __debug__:
        raise ValueError("Run the examples with assertions enabled")
    tests()
    geometric()
    blocked()
    directed()
    generated(60)
    print(
        "Exact classroom cases, 60 exact order grids and 60 generated economies "
        "(420 joint solves) passed."
    )
