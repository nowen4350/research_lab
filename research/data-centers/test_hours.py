import itertools
import math
from collections import Counter

import pytest
from hours import dispatch, fill, ideal_capacity, normalize, pool, shifted_backup, summarize
from ledger import read


def test_periodic_storage_has_no_free_initial_energy():
    assert dispatch([0, 0], 500)["backup_gwh"] == 2
    for seq in ([0, 2], [2, 0]):
        assert dispatch(seq, 1, efficiency=1)["backup_gwh"] == 0
        result = dispatch(seq, 1)
        assert result["loss_gwh"] == result["backup_gwh"] == 0.15
        assert result["hours_needing_backup"] == 1
    assert dispatch([1, 1, 1], 4)["backup_gwh"] == 0
    assert dispatch([2, 2, 2], 4)["curtailed_gwh"] == 3


def test_ideal_storage_iff_on_every_short_integer_trace():
    # Compare the Lean characterization with brute-force opening levels and dispatch.
    checked = 0
    for xs in itertools.product(range(4), repeat=5):
        if sum(xs) != len(xs):
            continue
        prefixes = list(itertools.accumulate((v - 1 for v in xs), initial=0))
        swing = ideal_capacity(xs)
        assert swing == max(a - b for a in prefixes for b in prefixes)
        for cap in range(6):
            fits = any(all(0 <= opening + d <= cap for d in prefixes) for opening in range(cap + 1))
            assert fits == (swing <= cap)
            assert fits == (dispatch(xs, cap, efficiency=1, power=5)["backup_gwh"] == 0)
            checked += 1
    assert checked == 606


def test_power_limit_survives_large_energy_store():
    assert ideal_capacity([0, 0, 0, 4]) == 3
    assert dispatch([0, 0, 0, 4], 100, efficiency=1)["backup_gwh"] == 2
    assert dispatch([0, 0, 0, 4], 3, efficiency=1, power=3)["backup_gwh"] == 0


def test_rotation_storage_and_energy_balance():
    for seq in itertools.product([0, 0.75, 1.5, 3], repeat=4):
        small = dispatch(seq, 0.8)
        assert small == dispatch(seq[2:] + seq[:2], 0.8)
        assert dispatch(seq, 2)["backup_gwh"] <= small["backup_gwh"]
        assert (
            abs(sum(seq) + small["backup_gwh"] - 4 - small["curtailed_gwh"] - small["loss_gwh"])
            < 0.0002
        )


def test_fill_preserves_each_report_and_adds_only_missing_region_to_pool():
    assert fill([None, None]) == [0, 0]
    with pytest.raises(ValueError):
        fill([1, None])
    s = [(1, 1, 1, 2, 4)] * 49
    s[24] = (1, 0, 1, None, 15)
    s[-1] = (1, 1, 1, 8, 24)
    regions, missing = pool({"TEX": s, "pooled": [(2, 1, 2, 25, 25)] * 49})
    assert missing["TEX"] == [1, 0]
    assert regions["pooled"][24][3:] == (30, 25)
    assert regions["pooled"][25][3:] == (25, 25)


@pytest.mark.parametrize("bad", [[], [math.nan], [math.inf], [-1, 3]])
def test_invalid_profile(bad):
    with pytest.raises(ValueError):
        ideal_capacity(bad)
    with pytest.raises(ValueError):
        dispatch(bad, 4)


def test_energy_normalization_and_coverage():
    assert normalize([-4, 0, 7]) == [0, 0, 3]
    with pytest.raises(ValueError):
        normalize([0, 0])
    with pytest.raises(ValueError):
        summarize([(1, 0, 1, None, 1)])
    with pytest.raises(ValueError):
        ideal_capacity([0, 1])
    assert summarize([(1, 1, 1, 1, 0), (1, 1, 1, 0, 2)])["ideal_energy_gwh"] == 0


def test_annual_summary_has_no_created_energy():
    years = read("hourly-results.json")
    counts = Counter()
    for year, h in (("2023", 8760), ("2024", 8784), ("2025", 8760)):
        assert set(years[year]["regions"]) == {"CAL", "MIDA", "TEX", "pooled"}
        for region in years[year]["regions"].values():
            assert region["hours"] == h
            for extra, capacities in region["cases"].items():
                for cell in capacities.values():
                    assert 0 <= cell["hours_needing_backup"] <= h
                    assert 0 <= cell["peak_backup_gw"] <= 1
                    assert (
                        abs(
                            (float(extra) - 1) * h
                            + cell["backup_gwh"]
                            - cell["loss_gwh"]
                            - cell["curtailed_gwh"]
                        )
                        < 0.0002
                    )
                    counts[year] += 1
    assert counts == {"2023": 16, "2024": 16, "2025": 72}


def test_flexible_load_matches_every_three_hour_discrete_optimum():
    # Half-GWh units, one half fixed each hour and three to allocate across 3h.
    choices = [a for a in itertools.product(range(3), repeat=3) if sum(a) == 3]
    for supply in itertools.product((0, 0.5, 1, 1.5, 2), repeat=3):
        best = min(
            sum(max(0, (1 + w) / 2 - x) for x, w in zip(supply, s, strict=True)) for s in choices
        )
        assert shifted_backup(supply, 0.5, 0.5, 3) == best
        rigid = dispatch(supply, 0)["backup_gwh"]
        assert shifted_backup(supply, 0.5, 0, 3) == rigid
        assert shifted_backup(supply, 0, 0.5, 3) == rigid
    with pytest.raises(ValueError):
        shifted_backup([0, 2], 0.5, 0.5, 3)
