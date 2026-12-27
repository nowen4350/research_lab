from fractions import Fraction as F
from itertools import product

import pytest

from research.leverage.spillover import HERE, best, chart, contract, delays, read, report


def test_replay():
    frozen = read(HERE / "spillover.json")
    assert report(frozen["rows"], read(HERE / "spillover-files.json")) == frozen
    assert frozen["publication"]["median"] == 6
    assert frozen["uk_statement_gaps"]["open.html"] == 169
    assert frozen["to_visible"] == [
        x + y for x, y in zip(frozen["to_print"], frozen["after_print"], strict=True)
    ]


def test_malformed():
    with pytest.raises(ValueError, match="fifteen"):
        chart("_Flourish_data = {}")
    with pytest.raises(ValueError):
        delays([["2025-12-01", "2025-11-02", "2026-05-15"]] * 5)


def test_entry_and_commitment():
    assert best(1, 0)["best"] == "demo"
    assert [best(F(1, 10), v)["best"] for v in (0, F(1, 5), F(2, 5))] == ["test", "test", "decline"]
    for i, j, k, cost in product(range(11), range(11), range(11), (0, 1)):
        p, x, f = F(i, 10), F(j, 10), F(k, 10)
        net, a, b = contract(p, x, f, cost)
        value = 0
        for weight, passed, expense, gain, enters in [
            (p, 1, 2 * x, 6, a),
            (1 - p, f, 7 * x, -8, b),
        ]:
            assert enters == max([False, True], key=lambda join: join * (passed * 6 - expense))
            if enters:
                value += weight * (passed * (gain - cost) + (1 - passed) * (-cost))
        assert value == net
