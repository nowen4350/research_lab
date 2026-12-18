"""Small invented timetables. These tests use no airline records."""

import json
from fractions import Fraction as F
from itertools import combinations, product
from math import nan

import dispatch as desk
import flights
import pytest


def service(number, month=12, dest="ATL", dep=0, arr=0):
    return (2013, month, 3, "JFK", dest, "XX", number, 1130, 800, dep, arr)


def test_split_excludes_older_target_routes_later_training_and_the_buffer():
    training = [
        service(1, 1, "OTHER", -1, 14),
        service(2, 9, "OTHER", 15, 15),
        service(3, 10, "OTHER", 0, nan),
    ]
    forbidden = [service(4, 1), service(5, 11, "OTHER"), service(6, 12, "OTHER")]
    held = [service(7, dep=nan), service(8, dep=30, arr=nan)]
    counts, test, routes, _, n = flights.split(training + forbidden + held)
    assert n == 8
    assert routes == {("JFK", "OTHER")}
    assert counts == {"JFK/1/1": [1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1]}
    assert test == {
        "1203/JFK/ATL/XX/7/1130": ("JFK/1/1", None, False),
        "1203/JFK/ATL/XX/8/1130": ("JFK/1/1", 4, None),
    }
    assert flights.split(reversed(training + forbidden + held))[:3] == (counts, test, routes)
    with pytest.raises(ValueError, match="Duplicate"):
        flights.split(held * 2)


def test_assignment_never_needs_arrival_or_departure_data(tmp_path, monkeypatch):
    keys = {"1203/JFK/ATL/XX/1/1130": "A", "1203/JFK/ATL/XX/2/1130": "A"}
    monkeypatch.setattr(desk, "TEST", 2)
    monkeypatch.setattr(desk, "TRAIN", 11)
    monkeypatch.setattr(desk, "SLOTS", 0)
    monkeypatch.setattr(desk, "DESTINATIONS", ["ATL"])
    monkeypatch.setattr(desk, "HERE", tmp_path)
    (tmp_path / "counts.jsonl").write_bytes(flights.encode([["A", [1] * 11]]))
    (tmp_path / "schedule.jsonl").write_bytes(flights.encode(keys.items()))
    (tmp_path / "seals.jsonl").write_text('{"arrivals":"a","departures":"b"}')
    forecast, manifest = desk.freeze(tmp_path)
    (tmp_path / "commitment.json").write_text(json.dumps(manifest))
    for name in ("departures", "arrivals"):
        (tmp_path / f"{name}.jsonl").write_bytes(b"Unreadable garbage")
    assert desk.freeze(tmp_path, check=True) == (forecast, manifest)
    (tmp_path / "predictions.json").write_text("{}")
    with pytest.raises(ValueError, match="Private predictions"):
        desk.freeze(tmp_path, check=True)


def test_context_and_delay_boundaries():
    assert flights.context("JFK", 959, 599) == "JFK/0/0"
    assert flights.context("EWR", 1000, 600) == "EWR/1/1"
    assert flights.context("LGA", 1400, 1500) == "LGA/2/2"
    assert flights.context("JFK", 1800, 99) == "JFK/3/0"
    rows = [service(i, dep=d) for i, d in enumerate([-9, 0, 4, 5, 14, 15, 29, 30])]
    assert [v[1] for v in flights.split(rows)[1].values()] == [0, 1, 1, 2, 2, 3, 3, 4]


def test_exact_rule_matches_all_contingent_choices():
    pooled = [83, 7, 56, 21, 76, 19, 35, 25, 9, 50, 23]
    for local in [[0] * 11, [20, 1, 9, 2, 1, 9, 10, 8, 0, 2, 11], pooled]:
        model = desk.rule(local, pooled)
        # Direct fractional prior, with a separate cell for no grade.
        mass = [
            v + 100 * F(2 * w + 1, 2 * sum(pooled) + 11) for v, w in zip(local, pooled, strict=True)
        ]

        def error(actions, mass=mass):
            return sum(mass[2 * i] if a else 3 * mass[2 * i + 1] for i, a in enumerate(actions))

        best = min(error(actions) for actions in product([False, True], repeat=5))
        default = min(error([a] * 5) for a in [False, True])
        assert best == error(model["response"])
        assert default == error([model["default"]] * 5)
        assert (default - best) / sum(mass) == model["gain"] >= 0


def test_daily_cap_and_exact_best_allocation_irrespective_of_input_order():
    counts = {"x": [44, 1, 15, 6, 2, 26, 53, 7, 50, 3, 2], "y": [20] * 11}
    schedule = {f"{day}/{i}": k for day in ["1201", "1202"] for i, k in enumerate("xyxxyzxyx")}
    decision = desk.plan(counts, schedule)
    assert desk.plan(counts, dict(reversed(schedule.items()))) == decision
    for day in ["1201", "1202"]:
        rows = [row for key, row in decision["reservations"].items() if key.startswith(day)]
        for policy in desk.BUDGETED:
            assert sum(r[policy] for r in rows) == 2

        def gain(subset):
            return sum(decision["rules"][r["context"]]["gain"] for r in subset)

        assert gain([r for r in rows if r["value"]]) == max(map(gain, combinations(rows, 2)))
    with pytest.raises(ValueError, match="nonempty"):
        desk.plan(counts, {})
    with pytest.raises(ValueError, match="eleven"):
        desk.plan({"x": [-1] * 11}, schedule)
