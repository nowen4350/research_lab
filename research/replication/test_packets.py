"""All examples are synthetic. Exercise enumeration, separation and grading offline."""

import json
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, permutations, product
from math import comb

import forecast
import pytest
from diagnose import changes, fixed_lists
from grade import summary
from packets import (
    COUNTS,
    POLICIES,
    allocations,
    chance,
    draws,
    gain,
    high,
    predict,
    predictive,
)
from sites import check, role, save, split


def sites(hits, n=4):
    return [True] * hits + [False] * (n - hits)


def test_beta_binomial_by_ordered_draws():
    for k in COUNTS:
        counts = Counter()
        for bits in product([0, 1], repeat=4):
            yes, no, mass = 1 + k, 5 - k, F(1)
            for bit in bits:
                mass *= F(yes if bit else no, yes + no)
                yes, no = yes + bit, no + 1 - bit
            counts[sum(bits)] += mass
        assert counts == {j: predictive(k, j) for j in COUNTS}
    assert [gain(k) for k in COUNTS] == [0, 0, F(1, 84), F(1, 7), F(1, 84)]
    assert not high(3, 4)
    assert high(4, 4)
    with pytest.raises(ValueError, match="Pilot"):
        gain(5)


def test_site_sampling_without_replacement():
    for n in range(4, 13):
        for hits in range(n + 1):
            exact = Counter(sum(choice) for choice in combinations(sites(hits, n), 4))
            weights = draws(sites(hits, n))
            assert weights == tuple(exact[k] for k in COUNTS)
            assert sum(weights) == comb(n, 4)
    for bad in ([True] * 3, [0, True, True, True]):
        with pytest.raises(ValueError, match="binary"):
            draws(bad)


def test_rank_ties_and_full_or_empty_capacity():
    assert chance([], 1) == 1
    assert chance([], 0) == 0
    assert chance([(0, 1, 0)] * 27, 7) == F(1, 4)
    assert chance([(0, 0, 1), (1, 2, 3)], 1) == 0
    assert chance([(0, 0, 1), (1, 2, 3)], 2) == F(1, 3)
    with pytest.raises(ValueError, match="budget"):
        chance([(0, 0, 0)], 2)


@pytest.mark.parametrize("slots", [0, 1, 2, 3])
def test_compare_with_all_pilots_tie_orders_and_packets(slots):
    pilot = {"a": sites(3, 5), "b": sites(4, 5), "c": sites(2, 5)}
    packet = {"a": sites(4, 5), "b": sites(2, 5), "c": sites(5, 5)}
    result = predict(pilot, packet, slots=slots)
    # Independent ranking classes in order of increasing priority.
    classes = {
        "value": [0, 0, 1, 2, 1],
        "uncertainty": [0, 1, 2, 1, 0],
        "optional": [0, 0, 0, 1, 0],
    }
    pilot_draws = [list(map(sum, combinations(v, 4))) for v in pilot.values()]
    for method, priority in classes.items():
        total = 0
        read, occupied, changed = Counter(), Counter(), Counter()
        for counts in product(*pilot_draws):
            available = dict(zip(pilot, counts, strict=True))
            for order in permutations(pilot):
                chosen = sorted(order, key=lambda t: -priority[available[t]])[:slots]
                if method == "optional":
                    chosen = [t for t in chosen if available[t] == 3]
                # Average each task's final prediction over its five possible packets.
                total += 5
                for task, k in available.items():
                    for extra in combinations(packet[task], 4):
                        yes = k + sum(extra) >= 6 if task in chosen else k == 4
                        read[task] += task in chosen
                        occupied[task] += yes
                        changed[task] += yes != (k == 4)
        assert total == 3750
        for task in pilot:
            item = result[task][method]
            assert item["forecast_high"] == F(occupied[task], total)
            assert item["packets"] == F(read[task], total)
            assert item["up"] + item["down"] == F(changed[task], total)
    for method in POLICIES:
        spend = sum(item[method]["packets"] for item in result.values())
        if method not in ("stop", "optional"):
            assert spend == slots


def test_packet_contents_do_not_change_allocation():
    pilot = {str(k): sites(k, 6) for k in COUNTS}
    empty = predict(pilot, {task: sites(0) for task in pilot}, slots=2)
    full = predict(pilot, {task: sites(4) for task in pilot}, slots=2)
    for task, methods in empty.items():
        for method, item in methods.items():
            for field in ("packets", "predicted_gross_gain"):
                assert item[field] == full[task][method][field]
    assert empty != full
    with pytest.raises(ValueError, match="differ"):
        predict(pilot, {}, slots=2)
    with pytest.raises(ValueError, match="Budget"):
        allocations({}, 0)


def test_forecast_error_costs_and_slate_guard():
    pilot = {"a": sites(3), "b": sites(4), "c": sites(2)}
    packet = {"a": sites(3), "b": sites(0), "c": sites(4)}
    totals = predict(pilot, packet, slots=1)
    slates = {"a": 1, "b": 1, "c": 2}
    rows = [[key, s, family, key == "a"] for key, s in slates.items() for family in ("u", "v")]
    output = summary(totals, slates, rows)
    scores = output["policies"]
    assert scores["stop"]["total_loss"] == 3
    assert scores["value"]["total_loss"] == F(202, 100)
    assert scores["uniform"]["error_loss"] == F(8, 3)
    assert scores["uncertainty"]["total_loss"] == F(502, 100)
    assert output["uniform_minus_value_loss"] == F(2, 3)
    assert output["omit_one_family_range"] == [F(2, 3), F(2, 3)]
    # Same error loss in the first slate. Spending a third of a packet more loses.
    assert output["by_slate"]["1"]["margin"] == -F(1, 150)
    assert sum(s["margin"] for s in output["by_slate"].values()) == F(2, 3)
    assert not output["advance"]
    switched = changes(pilot, packet, {"a": F(1), "b": F(0), "c": F(0)}, slots=1)
    assert list(switched) == ["3"]
    assert switched["3"]["realized_gain"] == switched["3"]["rate_when_changed"] == 1
    assert switched["3"]["predicted_rate_when_changed"] == F(56, 75)
    with pytest.raises(ValueError, match="differ"):
        summary(totals, slates, rows[:-2])
    with pytest.raises(ValueError, match="Insufficient"):
        summary(totals, slates, rows[:-1])


def test_count_all_fixed_lists_preserving_ties():
    # Possible net returns for two purchases are 1/2, 0 and -1/2.
    assert fixed_lists([F(-1, 2), F(0), F(1, 2)], 2, F(-1, 2), F(0)) == {
        "lists": 3,
        "match_or_beat_fixed": 2,
        "beat_value": 2,
        "beat_stop": 1,
    }
    with pytest.raises(ValueError, match="Insufficient"):
        fixed_lists([], 1, F(0), F(0))


def test_first_sample_trimmed_by_family_not_outcome():
    rows = [
        ("x", "castab | Slate1_en", "r", 0.6),
        ("x", "cas | Slate_1_fr", "r", 0.099),
        ("y", "cas | Slate2_en", "r", -0.1),
    ]
    panels = split(rows)
    assert panels == split(reversed(rows))
    kept = panels[role("cas")]
    assert kept == [["x", 1, "cas", False], ["y", 2, "cas", True]]
    assert sum(map(len, panels.values())) == 2
    with pytest.raises(ValueError, match="wrong partition"):
        check(kept, next(name for name, values in panels.items() if not values))
    with pytest.raises(ValueError, match="coverage"):
        check([], "pilot")
    for bad in (
        rows[0],
        ("x", "alt | Slate2_en", "r", 0.1),
        ("a", "x | Slate1_", "r", float("nan")),
    ):
        with pytest.raises(ValueError):
            split([*rows, bad])


def test_freeze_does_not_touch_evaluation_and_detects_drift(tmp_path, monkeypatch):
    def synthetic(root, name):
        assert root == tmp_path and name in ("pilot", "packet")
        return [[str(i), 1, str(j), j == 0] for i in range(8) for j in COUNTS], name

    monkeypatch.setattr(forecast, "read", synthetic)
    monkeypatch.setattr(forecast, "HERE", tmp_path)
    _, _, manifest = forecast.freeze(tmp_path)
    (tmp_path / "commitment.json").write_text(json.dumps(manifest))
    assert forecast.freeze(tmp_path, verify=True)[2] == manifest
    path = tmp_path / "predictions.json"
    with pytest.raises(ValueError, match="differs"):
        save(path, b"unrelated")
    path.write_text("{}")
    with pytest.raises(ValueError, match="do not reproduce"):
        forecast.freeze(tmp_path, verify=True)
