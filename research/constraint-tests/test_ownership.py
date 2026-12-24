from itertools import product

import pytest
from ownership import HERE, gap, read, record, table_line, verify


def test_accounting_inputs():
    assert table_line("Net loss ... $ (1,200) $ (36) —", "Net loss", 3) == [-1200, -36, 0]
    for item in ("Net loss 30", "Net loss % 1", "Net loss 1 2\nNet loss 3 4"):
        with pytest.raises(ValueError):
            table_line(item, "Net loss", 2)
    rows = {"2024": -428033}
    with pytest.raises(ValueError):
        record(rows, 2024, -429536)
    s = read(HERE / "ownership.json")
    verify(s)
    s["jihu"]["2026"]["outside"] += 1
    with pytest.raises(ValueError):
        verify(s)


def test_extreme_transfer():
    # Allow a third region by letting a unit leave either side independently.
    # The worst two-period corner is also a valid two-region movement.
    n = 0
    for u, v, c, d in product(range(3, 6), repeat=4):
        for x, y in product(range(3), repeat=2):
            worst = min(
                gap(u + i, v + j, c + k, d + z)
                for i, j, k, z in product(
                    range(-x, x + 1), range(-x, x + 1), range(-y, y + 1), range(-y, y + 1)
                )
            )
            assert (
                worst
                == gap(u + x, v - x, c - y, d + y)
                == gap(u, v, c, d) - x * (c + d) - y * (u + v)
            )
            n += 1
    assert n == 729


def test_price_only():
    n = 0
    for timely, old, new in product(range(10), repeat=3):
        if new < old:
            continue
        start = min(timely, old)
        assert min(timely, new) - start == min(timely - start, new - old)
        n += 1
    assert n == 550
    # Receipts for local buyers, common vendor and wage shares in eighths.
    for share in range(9):
        a = 8 * 2 * 4 + (8 - share) * 4 - share * 4
        # B owns the complementary share of both fee streams.
        b = 8 * 2 * 1 + share * 4 - (8 - share) * 4
        assert a + b == 8 * 2 * 5
        assert (a > b) == (share < 7)
