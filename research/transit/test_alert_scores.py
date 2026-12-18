"""Cross-check the reservation budget, paired bounds and scoring gate on synthetic services."""

from itertools import combinations, product
from statistics import mean

import alert_scores as replay
import pytest
from dispatch import FEE, POLICIES, plan


def example():
    counts = {
        "a": [70, 10, 20, 1, 10, 4, 4, 3, 1, 40, 9],
        "b": [40, 3, 80, 0, 6, 0, 1, 1, 2, 12, 2],
    }
    ids = [f"1201/EWR/XYZ/XX/{i}/0600" for i in range(8)]
    schedule = dict(zip(ids, "abbaabab", strict=True))
    bins = dict(zip(ids, [0, 4, 3, 2, None, 4, 1, 0], strict=True))
    actual = dict(zip(ids, [True, False, True, None, None, False, True, False], strict=True))
    return plan(counts, schedule), bins, actual


def test_expected_random_loss_matches_every_two_flight_subset():
    frozen, bins, actual = example()
    result = replay.summary(frozen, bins, actual)
    assert (result["graded"], result["no_departure"], result["no_arrival_after_departure"]) == (
        6,
        1,
        1,
    )
    losses = []
    for subset in combinations(bins, 2):
        loss = 2 * FEE
        for k, signal in bins.items():
            if signal is None or actual[k] is None:
                continue
            model = frozen["rules"][frozen["reservations"][k]["context"]]
            alert = model["response"][signal] if k in subset else model["default"]
            if alert != actual[k]:
                loss += 3 if actual[k] else 1
        losses.append(loss)
    assert len(losses) == 28
    assert result["policies"]["random"]["loss"] == mean(losses)
    assert result["policies"]["all"]["slots"] == 8
    assert result["policies"]["simple"]["slots"] == 8


def test_paired_bounds_are_sharp_over_every_missing_arrival():
    frozen, bins, actual = example()
    missing = [k for k, v in bins.items() if v is not None][:4]
    censored = actual | dict.fromkeys(missing)
    result = replay.summary(frozen, bins, censored)
    outcomes = [
        replay.summary(frozen, bins, censored | dict(zip(missing, labels, strict=True)))["policies"]
        for labels in product([False, True], repeat=len(missing))
    ]
    for control in set(POLICIES) - {"value"}:
        possible = [
            replay.per_hundred(row[control]["loss"] - row["value"]["loss"], len(bins))
            for row in outcomes
        ]
        assert [min(possible), max(possible)] == result[
            "value_gain_per_100_including_missing_arrivals"
        ][control]


def test_changed_observations_and_empty_scores_fail(monkeypatch):
    frozen, bins, actual = example()
    with pytest.raises(ValueError, match="IDs"):
        replay.summary(frozen, {}, actual)
    with pytest.raises(ValueError, match="No gradeable"):
        replay.summary(frozen, bins, dict.fromkeys(bins))
    with pytest.raises(ValueError, match="bin"):
        replay.summary(frozen, bins | {next(iter(bins)): 5}, actual)

    def verify(root, *, check):
        assert check
        return frozen, {"observations_sha256": {"departures": "original"}}

    monkeypatch.setattr(replay, "freeze", verify)
    monkeypatch.setattr(replay, "read", lambda root, name: (bins, "changed"))
    with pytest.raises(ValueError, match="Changed evaluation partition departures"):
        replay.evaluate(None)


def test_extra_checks_decompose_the_policy_difference_without_changing_choices():
    frozen, bins, actual = example()
    result = replay.summary(frozen, bins, actual)
    groups = result["exploratory_switches_if_checked"]
    assert sum(row["flights"] for row in groups.values()) == len(bins)

    def gross(label):
        return groups.get(label, {}).get("gross", 0)

    policies = result["policies"]
    assert (
        gross("value_only") - gross("near_only")
        == policies["near"]["loss"] - policies["value"]["loss"]
    )
    for name in ["value", "near"]:
        assert (
            gross(f"{name}_only") + gross("both")
            == policies["schedule"]["loss"] - policies[name]["loss"] + 2 * FEE
        )
