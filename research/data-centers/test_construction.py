from fractions import Fraction as F
from itertools import product
from math import fsum

import pytest
from build_pace import annual_twh, exposure
from completion_rate import scenarios, simulate, transition
from construction import (
    DELAYS,
    change_twh,
    comparison,
    duration,
    energy_share,
    envelope,
    fit,
    mix,
    opening,
    stock,
)
from ledger import read


def test_delay_counts_the_start_month_and_excludes_the_opening_month():
    starts = [0, 3, 0, 0, 0]
    assert stock(starts, 3, 2) == 3
    assert stock(starts, 4, 2) == 0
    assert opening(starts, {2: 1}, 3) == 3
    assert opening(starts, {2: 0.5, 3: 0.5}, 4) == 1.5
    with pytest.raises(ValueError):
        opening(starts, {2: 1}, 1)
    with pytest.raises(ValueError):
        stock(starts, 2, 3)


def test_recover_a_known_mix_from_an_inventory():
    starts = [i % 7 + 1 for i in range(72)]
    weights = duration(3, 0.5, DELAYS)
    level = mix(weights, lambda d: stock(starts, len(starts), d))
    assert fit(starts, level, 0.5) == pytest.approx(weights)
    assert sum(weights.values()) == pytest.approx(1)
    assert min(weights.values()) >= 0
    with pytest.raises(ValueError):
        fit(starts, 999, 0.5)
    with pytest.raises(ValueError):
        fit(starts, 50, float("nan"))


def test_envelope_includes_all_three_point_mixtures_at_a_vertex():
    points = {1: (F(0), F(4)), 2: (F(1), F(6)), 3: (F(2), F(0)), 4: (F(1), F(5))}
    ends = envelope(points, F(1))
    assert ends["high"]["gw"] == 6
    assert ends["low"]["gw"] == 2
    for k in range(11):
        w = [F(k, 20), 1 - F(k, 10), F(k, 20)]
        assert fsum(x * points[i][0] for i, x in enumerate(w, 1)) == 1
        assert 2 <= fsum(x * points[i][1] for i, x in enumerate(w, 1)) <= 6
    with pytest.raises(ValueError):
        envelope(points, F(3))


def test_flow_conserved_and_two_stationary_calculations_agree():
    weights = {1: 0.125, 2: 0.625, 5: 0.25}
    survival = transition(weights)
    for seq in product(range(3), repeat=4):
        starts = list(seq) + [0] * 5
        for rate in (0.5, 1, 2):
            levels, exits = simulate(starts, survival, [rate] * len(starts))
            assert levels[-1] == 0
            assert sum(exits) == pytest.approx(sum(starts))
            for i, (level, out) in enumerate(zip(levels, exits, strict=True)):
                before = levels[i - 1] if i else 0
                assert before + starts[i] == pytest.approx(level + out)
                if rate == 1:
                    direct = sum(w * starts[i - d] for d, w in weights.items() if i >= d)
                    assert out == pytest.approx(direct)


def test_known_slowdown_and_recovery_with_no_future_feedback():
    w = {1: 0.5, 3: 0.5}
    starts = [3] * 20
    inv, exits = simulate(starts, transition(w), [1] * 4 + [0.5] * 4 + [1.5] * 12)
    cases = scenarios(starts, w, 4, 7, inv[6], 8, sum(exits[8:]))
    assert cases["persistent"][0] == pytest.approx(0.5)
    assert cases["target"][0] == pytest.approx(1.5)
    assert cases["target"][1] == pytest.approx(exits)
    assert cases["recovery"][1][:8] == pytest.approx(exits[:8])
    changed = scenarios(starts[:8] + [4] * 12, w, 4, 7, inv[6], 8, 48)
    assert changed["persistent"][0] == cases["persistent"][0]
    with pytest.raises(ValueError):
        scenarios(starts, w, 4, 7, inv[6], 8, 999)
    with pytest.raises(ValueError):
        transition({1: 0.5})


@pytest.mark.parametrize("ramp", [0, 3, 6, 12])
def test_monthly_integration_matches_annual_identity(ramp):
    # 1 GW every month for three years. At steady entry the yearly increment is
    # the annual load of 12 GW at maturity, irrespective of the ramp length.
    monthly = dict.fromkeys(range(60, 96), 1.0)
    summary = change_twh(monthly, ramp, 0.8)
    mature = annual_twh(12, 0.8)
    assert summary["total"] == pytest.approx(mature)
    assert summary["2027"] == pytest.approx(mature * exposure(0, ramp), abs=0.00051)
    assert sum(energy_share(m, ramp) for m in range(1, 13)) / 12 == pytest.approx(exposure(0, ramp))


def test_empirical_certificate_and_energy_arithmetic():
    result = read("construction-results.json")
    cert = result["lean_certificate"]
    assert cert["delays"] == len(DELAYS) == 43
    assert cert["max_lhs"] <= 6925
    assert result["bounded_mixtures_gw"]["high"]["gw"] <= (6925 - 72 * 58) / 100
    assert result["stock_check_gw"]["attainable_latest_from_prior"]["high"]["gw"] < 58
    assert sum(result["quarter_gw"].values()) == pytest.approx(result["estimate"]["total_gw"])
    assert result["changing_rates"]["target"]["operating_gw"] == 30
    fleet = read("next-supply-results.json")["summary"]["change_2027_twh"]
    for key in ("adjusted", "listed"):
        assert comparison(result, fleet[key + "_after_5pct_loss"]) == result["grid_scenarios"][key]


def test_frozen_predictions_refer_to_the_models_and_original_inputs():
    from ledger import HERE, digest

    lock = read("construction-lock.json")
    hashes = lock["sha256"]
    assert len(hashes) >= 20
    assert hashes == {name: digest(HERE / name) for name in hashes}
    site = read("construction-results.json")
    fleet = read("next-supply-results.json")["summary"]["change_2027_twh"]
    assert lock["us_openings_gw"] == {
        "estimate": site["estimate"]["total_gw"],
        "benchmark": 30,
        **{k: site["changing_rates"][k]["operating_gw"] for k in ("persistent", "recovery")},
    }
    assert lock["us_net_change_twh"] == {k: fleet[k] for k in ("adjusted", "listed")}
    assert lock["novec_mw"] == read("meter-results.json")["july_2027_mw"]["three_year_growth"]
