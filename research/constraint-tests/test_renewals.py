from itertools import product

import pytest
from ct_sources import HERE, read
from renewals import split_dbx, table, verify


def test_columns_and_units():
    assert table("Revenue $ 2,521.0 $ 2,548.2", "Revenue", multiplier=1000) == [2548200, 2521000]
    assert table("Net revenues 10 100 % 20 100 %", "Net revenues", shares=True) == [20, 10]
    assert table("Loss from operations (40) (3) (20) n/m", "Loss from operations", shares=True) == [
        -20,
        -40,
    ]
    with pytest.raises(ValueError):
        table("Net revenues", "Net revenues")
    with pytest.raises(ValueError):
        table("Revenue 42", "Revenue")


def test_ratios():
    d = read(HERE / "renewals.json")
    verify(d)
    d["dbx"]["arpu_cents"][0] -= 200
    with pytest.raises(ValueError):
        split_dbx(d["dbx"])


def optimize(values, cost, w):
    def payoff(price):
        units = sum(x for x, v in zip(w, values, strict=True) if price <= v)
        return ((price - cost) * units, units, price)

    ans = max(map(payoff, (*values, cost)))
    # Independent grid with intermediate prices and a no-sale option.
    assert ans[0] == max(payoff(p / 2)[0] for p in range(-2, 2 * max((*values, cost)) + 4))
    return ans


def test_finite_optimum_and_bounds():
    count = 0
    for old, new in product(product(range(4), repeat=2), repeat=2):
        for c, d in product(range(3), repeat=2):
            for w in [(1, 1), (2, 1), (0, 2), (0, 0)]:
                a, x, _ = optimize(old, c, w)
                b, y, _ = optimize(new, d, w)
                shift = [n - d - (o - c) for o, n in zip(old, new, strict=True)]
                assert min(shift) * x <= b - a <= max(shift) * y
                count += 1
    assert count == 9216
    assert optimize((8, 12), 1, (1, 1)) == (14, 2, 8)
    assert optimize((2, 12), 0, (1, 1)) == (12, 1, 12)
