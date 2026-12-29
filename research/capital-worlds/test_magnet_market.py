"""Independent tiny production programs, bids, shared bottlenecks and hidden laws."""

from fractions import Fraction as F
from itertools import product

import pytest
from magnet_market import Lot, Plant, Run, auction, clear
from slot_bound import Row, peak, refine, score, supporting_weight


def enumerated(p, t=None, k=0):
    """Choose both sales freely, then discard infeasible inventory prefixes."""
    first = p.opening + p.incoming[0] + k * (t == 0)
    total = first + p.incoming[1] + k * (t == 1)
    return max(
        x + y
        for x in range(p.orders[0] + 1)
        for y in range(p.orders[1] + 1)
        if x <= p.slots[0] and y <= p.slots[1] and x <= first and x + y <= total
    )


def test_calendars_exhaustive():
    n = 0
    for q in product(range(3), repeat=8):
        p = Plant(q[:2], q[2:4], q[4:6], q[6], 2)
        k = q[7]
        absent = enumerated(p)
        prior = 2 * k
        for t in (0, 1, 2, None):
            r = Run(p, t, k)
            best = enumerated(p, t, k)
            out = p.build(t, k)
            assert out.total == best
            assert out.remaining + best == p.opening + sum(p.incoming) + k * (t in (0, 1))
            assert r.floor(False) <= r.floor(True) <= r.value() == 2 * (best - absent)
            assert r.value() <= r.ceiling() <= 2 * k
            assert r.value() <= prior
            prior = r.value()
            n += 1
    assert n == 26244


def test_single_lot_exhaustive():
    # Exact distributions chosen on joint two-plant paths, including zero mass.
    laws = ([1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 2], [2, 1, 0])
    bids = [F(i, 2) for i in range(8)]
    n = 0
    tied = refused = failed = displaced = False
    for stock_a, stock_b, size, ready_a, ready_b in product(
        range(3), range(3), range(4), [0, 1, None], [0, 1, None]
    ):
        a = Plant((0, 1), (1, 2), (2, 2), stock_a)
        b = Plant((1, 0), (1, 1), (1, 1), stock_b, 2)
        lot = Lot(size, 1, 2, (None, ready_a), ready_b)
        baseline = enumerated(a), enumerated(b)
        paths = {}
        independent = []
        for i, slip in enumerate((0, 1, None)):
            ta = None if None in (slip, ready_a) else ready_a + slip
            tb = None if None in (slip, ready_b) else ready_b + slip
            paths[i] = lot.runs(a, b, slip)
            independent.append((enumerated(a, ta, size), enumerated(b, tb, size // 2)))
        for weights in laws:
            x, y = [
                F(
                    sum(
                        w * (qty[j] - baseline[j])
                        for w, qty in zip(weights, independent, strict=True)
                    ),
                    sum(weights),
                )
                * (1 + j)
                for j in (0, 1)
            ]
            game = auction(paths, dict(enumerate(weights)), 1, F(1, 3))
            winner = "A" if x > y else "B" if y else "none"
            assert game.bids == (x, y)
            assert game.sale == (winner, min(x, y))
            assert game.net == max(0, x - y) - F(1, 3)
            tied |= x == y > 0
            refused |= ready_a is None and y > 0
            # Direct deviation payoffs against every alternative grid bid.
            for bid in bids:
                assert (x - y if bid > y else 0) <= game.net + F(1, 3)
                assert (y - x if bid >= x else 0) <= max(0, y - x)
            assert set(game.paths) == {i for i, w in enumerate(weights) if w}
            for i, out in game.paths.items():
                sales_a = independent[i][0] if winner == "A" else baseline[0]
                sales_b = independent[i][1] if winner == "B" else baseline[1]
                assert (out.a.total, out.b.total) == (sales_a, sales_b)
                assert sales_a - baseline[0] + 2 * (sales_b - baseline[1]) <= size
                assert out.displaced == independent[i][1] - sales_b
                assert out.net_a + out.net_b + min(x, y) + F(1, 3) == (
                    sales_a - baseline[0] + 2 * (sales_b - baseline[1])
                )
                displaced |= out.displaced > 0
                if i == 2 and winner == "A" and y:
                    assert out.net_a == -y - F(1, 3)
                    failed = True
            n += 1
    assert n == 1620 and tied and refused and failed and displaced


def test_peak_on_a_complete_rational_grid():
    # All edge crossings have reduced denominator at most four. 12 covers 1,2,3,4.
    grid = [(i, j) for i in range(13) for j in range(13 - i)]
    n = 0
    for x, y, u, v in product(range(-2, 3), repeat=4):
        pts = dict(a=(x, y), b=(u, v), fail=(0, 0))
        gap, law = peak(pts)
        best = max(max(0, x * i + u * j) - max(0, y * i + v * j) for i, j in grid)
        assert 12 * gap == best
        assert sum(law.values()) == 1 and min(law.values()) > 0
        values = [sum(p * pts[h][a] for h, p in law.items()) for a in (0, 1)]
        assert gap == max(0, values[0]) - max(0, values[1])
        theta = supporting_weight(pts, gap)
        assert 0 <= theta <= 1 and all(a - theta * b <= gap for a, b in pts.values())
        n += len(grid)
    assert n == 56875
    with pytest.raises(ValueError):
        peak({"a": (3, 1)})
    with pytest.raises(ValueError):
        supporting_weight(pts, -1)


def test_refinement_against_tiny_buyer_pairs():
    # Enumerate bids by counting delivery tickets. No calls to the peak routine for the oracle.
    laws = [(i, j) for i in range(13) for j in range(13 - i)]
    n = 0
    for sa, sb, a_first, b_first, size, fees in product(
        range(2), range(2), range(2), range(2), range(3), [(0, 0, 0), (0, 0, 1), (0, 1, 2)]
    ):
        a = Plant((a_first, 0), (1, 1), (1, 1), sa)
        b = Plant((b_first, 0), (1, 1), (1, 1), sb)
        lot = Lot(size, 1, 1, (None, 1, 0), 0)
        leaves = [lot.runs(a, b, k) for k in (0, 1, None)]
        groups = {"s": {str(i): Row(z.values(), z.rival) for i, z in enumerate(leaves)}}

        def delta(p, t, size=size):
            return enumerated(p, t, size) - enumerated(p)

        regrets = [0, 0, 0]
        for i, j in laws:
            other = i * delta(b, 0) + j * delta(b, 1)
            values = [0, i * delta(a, 1), i * delta(a, 0) + j * delta(a, 1)]
            net = [max(0, x - other) - 12 * f for x, f in zip(values, fees, strict=True)]
            regrets = [max(old, max(net) - v) for old, v in zip(regrets, net, strict=True)]
            n += 1
        exact = tuple(F(r, 12) for r in regrets)
        result = refine(groups, fees)
        assert (
            tuple(w.regret for w in score(groups, fees, {r: r.value() for r in result.floors}))
            == exact
        )
        for t in result.trace:
            assert all(t.lower[i] <= r <= t.upper[i] for i, r in enumerate(exact))
        assert result.trace[-1].contenders == tuple(
            i for i, r in enumerate(exact) if r == min(exact)
        )
    assert n == 13104


def test_reject_impossible_or_ambiguous_inputs():
    p = Plant((0,), (1,), (1,))
    leaf = Lot(1, 1, 1, (0,), 0).runs(p, p, 0)
    for law in ({}, {"x": 0}, {"x": -1}, {"other": 1}):
        with pytest.raises(ValueError):
            auction({"x": leaf}, law, 0, 0)
    with pytest.raises(ValueError):
        Plant((0,), (1, 2), (2,))
    with pytest.raises(ValueError):
        Lot(1, 0, 1, (None,), 0)
    with pytest.raises(ValueError):
        Lot(1, 1, 1, (-1,), 0)
    with pytest.raises(ValueError):
        clear(1.0, 1)
    with pytest.raises(ValueError):
        refine({}, (0, 1))


def test_inconsistent_supplier_replies(monkeypatch):
    p = Plant((10,), (10,), (10,))
    rival = Run(p, 0, 10)  # True incremental value is zero.
    groups = {"s": {"live": Row((0, 10), rival), "fail": Row((0, 0), Run(p, None, 10))}}
    assert refine(groups, (0, 4)).trace[-1].contenders == (1,)
    monkeypatch.setattr(Run, "floor", lambda self, prefix: 11)
    with pytest.raises(ValueError, match="Invalid continuation reply"):
        refine(groups, (0, 4))
    monkeypatch.setattr(Run, "floor", lambda self, prefix: 1)
    with pytest.raises(ValueError, match="Inconsistent continuation bounds"):
        refine(groups, (0, 4))
