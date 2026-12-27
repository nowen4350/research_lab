import itertools

import pytest

from research.leverage.outlook import HERE, build, cost, pick, read


def test_saved():
    x = read(HERE / "outlook.json")
    assert build(x["ledger"]) == x
    assert len(x["ledger"]["eligible"]) == 34
    assert x["ledger"]["matched"]["both"] == 351
    assert x["passes_per_dollar_factor_70pct_floor"] == {
        "0": 8.1792,
        "1": 1.5589,
        "10": 1.1254,
        "60": 1.0843,
    }
    assert x["labor"]["fees_per_pass"]["25"]["cost_ratio"][0] > 1
    assert x["labor"]["fees_per_pass"]["10"]["cost_ratio"][1] < 1


def test_floor_can_bind_at_equality():
    r = {"system": "a", "date": "2025-02-02", "passes": 300, "dollars": 12}
    assert pick([r], "2025-02-01", 60) is None
    assert pick([r], "2025-02-02", 61) is None
    assert pick([r], "2025-02-02", 60, 1)["per_success"] == round(512 / 300, 6)


def test_denom_and_coverage():
    with pytest.raises(ValueError):
        cost(50, 0, 0)
    ledger = read(HERE / "outlook.json")["ledger"]
    ledger["matched"]["neither"] -= 1
    with pytest.raises(ValueError, match="overlap"):
        build(ledger)


def test_chooser_compared_with_simple_rebilling():
    rows = read(HERE / "outlook.json")["ledger"]["eligible"]
    for year, floor, fee in itertools.product([2025, 2026], range(0, 101), [0, 0.25, 1, 2, 10, 60]):
        cutoff = f"{year}-12-31"
        values = [
            (r["dollars"] + 500 * fee) / r["passes"]
            for r in rows
            if int(r["date"][:4]) <= year and r["passes"] / 500 >= floor / 100
        ]
        got = pick(rows, cutoff, floor, fee)
        if values:
            assert got["per_success"] == round(min(values), 6)
        else:
            assert got is None
