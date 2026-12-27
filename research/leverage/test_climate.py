import pytest

from research.leverage.climate import COLUMNS, HERE, dispatch, portfolio, read


def test_balance_and_signs():
    results = portfolio(read(HERE / "climate.json")["rounded_gwh"])
    assert len(COLUMNS) == 9
    assert all(v[0] == sum(v[1:]) for v in results["delta_gwh"].values())
    assert results["groups"] == {
        "hydro_down": {"n": 12, "fossil_up": [2004, 2007, 2008, 2012, 2014, 2018, 2020, 2021]},
        "hydro_up": {"n": 12, "fossil_up": [2003, 2006]},
        "unchanged": {"n": 0, "fossil_up": []},
    }


def test_no_gaps_no_double_count():
    data = read(HERE / "climate.json")["rounded_gwh"]
    data["2022"][1] += 50
    with pytest.raises(ValueError, match="rounding"):
        portfolio(data)
    del data["2022"]
    with pytest.raises(ValueError, match="25 annual"):
        portfolio(data)


def test_dispatch_against_feasible_allocations():
    from itertools import product

    for h, t, c, b in product(range(6), repeat=4):
        unsupplied, gas = min(
            (h + t - x - y, y) for x in range(c + 1) for y in range(b + 1) if x + y <= h + t
        )
        assert dispatch(h, t, c, b) == [gas, unsupplied]


@pytest.mark.parametrize("bad", [-1, True, 0.5])
def test_nonnegative_integer_energy(bad):
    with pytest.raises(ValueError):
        dispatch(10, 0, bad, 2)
