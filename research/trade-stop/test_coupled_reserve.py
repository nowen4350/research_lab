"""Independent counts, polynomial identities and negative controls."""

import itertools
import json
from fractions import Fraction as F

import coupled_reserve as r
import pytest


def test_report_matches():
    out = json.loads(r.RESULTS.read_text())
    assert r.report() == out
    rows = out["benchmarks"]
    assert r.optimum(F(1)) == rows["best_extreme"] == r.optimum(-1)
    assert rows["serial"] == rows["together"] == r.optimum(0)
    assert rows["wrong_extreme"] == 2 * r.optimum(0) - r.optimum(1)
    values = [
        r.service(s, z) for z, s in [(0, 1), (F(1, 2), -1), (1, 1), (F(1, 4), -1), (F(1, 4), 1)]
    ]
    assert values == [
        out["calibration"][k] for k in ["start", "midpoint", "end", "quarter_low", "quarter_high"]
    ]


def test_all_small_paths():
    # Enumerate strings X/Y, recomputing the rate directly at each step.
    for n in range(1, 6):
        values = []
        for xs in itertools.combinations(range(2 * n), n):
            x = y = 0
            cost = F(0)
            for k in range(2 * n):
                cost += r.service(1, F(y if k in xs else x, n)) / n
                x += int(k in xs)
                y += int(k not in xs)
            values.append(cost)
        assert min(values) == r.discrete(n, 0, n, 1)
        assert max(values) == 1536 - r.discrete(n, 0, n, -1)
        assert 741 <= min(values) <= 768 <= max(values) <= 795


@pytest.mark.parametrize("n", [8, 16, 32, 64, 128])
def test_axis_grid(n):
    assert r.discrete(n, 0, n, 0) == 768
    assert r.discrete(n, 0, n, 1) == 741 + F(48, n * n)
    assert r.discrete_gate(n) == F(357, 16) + F(60, n * n)


def path_charge(s, stages):
    # Simpson's rule is exact on the cubic. Within each listed stage,
    # progress is linear in a path parameter, not necessarily in clock time.
    x = y = cost = 0.0
    for _, a, b in stages:

        def average(lft, rgt):
            return (r.service(s, lft) + 4 * r.service(s, (lft + rgt) / 2) + r.service(s, rgt)) / 6

        cost += (a - x) * average(y, b) + (b - y) * average(x, a)
        x, y = a, b
    assert (x, y) == (1, 1)
    return cost


def test_realizable():
    for a in range(-40, 41):
        v = a / 40
        for s in [-1, -0.25, 0, 0.75, 1]:
            assert path_charge(s, r.plan(v)) == pytest.approx(768 + 27 * s * v, abs=1e-9)
    for i in range(17):
        q = i / 64
        for s in (-1, 0, 1):
            delta = path_charge(s, r.inspection_plan(s, q)) - r.optimum(s)
            expected = 0 if s == 0 else r.gate_cost(q) if s > 0 else 256 * r.serial_amount(q)
            assert delta == pytest.approx(expected, abs=1e-9)


def test_probe_minimax():
    for q in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
        for e in (0, F(2), F(8), F(24), F(32)):
            bound = r.guaranteed(q, e)
            for i in range(-12, 13):
                s = F(i, 12)
                for j in range(-4, 5):
                    m = r.service(s, q) + e * F(j, 4)
                    decision = r.decision(q, e, m)
                    assert abs(decision) <= 1
                    assert 768 + 27 * s * decision - r.optimum(s) <= bound
            # The two hardest states give exactly the same reading.
            t = bound / 27
            m = r.service(F(0), q)
            assert all(abs(r.service(s, q) - m) <= e for s in (-t, t))
            for k in range(-4, 5):
                assert max(768 + 27 * s * F(k, 4) - r.optimum(s) for s in (-t, t)) >= bound


def test_challenge():
    for i in range(101):
        q = F(i, 100)
        c, tent = r.witness_pair(q)
        assert all(tent(z) == 0 for z in [0, F(1, 2), 1, q])
        assert 256 * tent(c) == 48
        for s in [-1, 1]:
            values = [2 - F(j, 100) + s * tent(F(j, 100)) for j in range(101)]
            assert all(a > b for a, b in itertools.pairwise(values))
        # Regret to the two displayed competitors for ANY fixed common score.
        for s in range(-30, 51):
            assert max(s, 48 - s) >= 24


def test_invalid():
    for func, args in [
        (r.optimum, (2,)),
        (r.turn_for_score, (1.01,)),
        (r.inspection_plan, (1, 0.3)),
        (r.gate_cost, (-1,)),
        (r.guaranteed, (0.5, -8)),
        (r.discrete, (0, 0, 0, 1)),
        (r.discrete_gate, (7,)),
        (r.witness_pair, (1.2,)),
    ]:
        with pytest.raises(ValueError):
            func(*args)
