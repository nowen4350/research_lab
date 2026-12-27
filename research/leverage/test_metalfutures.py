import pytest

from research.leverage.metalfutures import HERE, compare, growth, read


def test_replay_and_scaling():
    data = read(HERE / "metalfutures.json")
    assert compare(data["demand_kt"], data["unit_and_annual_prices"]) == data
    assert growth(27775, 34984, 15) == growth(27.775, 34.984, 15) == 1.5503
    assert data["demand_kt"]["Rare earth elements"][6] == 140
    assert data["price_change_pct_2026_2028"]["Copper"] < 0
    assert data["price_change_pct_2026_2028"]["Nickel"] > 0


def test_wrong_units():
    data = read(HERE / "metalfutures.json")
    data["unit_and_annual_prices"]["Gold"][0] = "$/mt"
    with pytest.raises(ValueError, match="unit"):
        compare(data["demand_kt"], data["unit_and_annual_prices"])


def test_scenario_bounds():
    data = read(HERE / "metalfutures.json")
    data["demand_kt"]["Graphite"].pop()
    with pytest.raises(ValueError, match="scenario"):
        compare(data["demand_kt"], data["unit_and_annual_prices"])


@pytest.mark.parametrize("bad", [0, -1])
def test_no_growth_through_zero(bad):
    with pytest.raises(ValueError):
        growth(10, bad, 5)
