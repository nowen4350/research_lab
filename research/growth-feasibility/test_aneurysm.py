"""Offline checks on invented scans and a hand-built R file."""

import random
import struct
from math import sqrt

import aneurysm
import pytest
from aneurysm_data import Reader, held_out, load, unpack


def test_reader_decodes_a_small_frame():
    def text(value):
        return struct.pack(">ii", 9, len(value)) + value

    def names(*values):
        return struct.pack(">ii", 16, len(values)) + b"".join(map(text, values))

    def tagged(name, value, first):
        symbol = struct.pack(">i", 1) + text(name) if first else struct.pack(">i", 1 << 8 | 255)
        return struct.pack(">i", 1026) + symbol + value

    end = struct.pack(">i", 254)
    column = struct.pack(">iidd", 14, 2, 30.0, 31.5)
    column += struct.pack(">iiii", 13, 2, 7, -(2**31))
    frame = struct.pack(">ii", 19 | 512, 2) + column
    frame += tagged(b"names", names(b"diam", b"ptnum"), True) + end
    raw = b"RDX2\nX\n" + struct.pack(">iii", 2, 0, 0) + tagged(b"aneur", frame, True) + end
    assert Reader(unpack(raw)).item() == {
        "aneur": {"diam": [30.0, 31.5], "ptnum": [7, None]}
    }
    with pytest.raises(ValueError, match="truncated"):
        Reader(raw[:60]).item()


def test_wrong_package_is_refused(tmp_path):
    path = tmp_path / "other.tar.gz"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match="digest"):
        load(path)


def test_episode_drops_coded_sizes():
    scans = [(60.0, 29.0), (65, 29), (67, 33), (68, 28), (69, 35), (70, 0), (71, 40)]
    assert aneurysm.episode(scans) == [(67, 33), (68, 28), (69, 35)]
    assert aneurysm.episode(scans[:2]) == []


def test_filter_matches_known_limits():
    exact = aneurysm.predict([(0, 40), (1, 42)], (1e-4, 0, 50, 0), 2)
    assert exact[0] == pytest.approx(44, abs=0.01)
    mean, sd = aneurysm.predict([(0, 40), (0, 42)], (2, 0, 0, 0), 5)
    assert mean == pytest.approx(41, abs=0.02)
    assert sd == pytest.approx(2 * sqrt(1.5), abs=0.01)


def test_fit_recovers_error_and_growth():
    rng, people = random.Random(3), []
    for _ in range(250):
        start, rate = rng.gauss(40, 5), rng.gauss(2, 1.5)
        people.append([(t, start + rate * t + rng.gauss(0, 3)) for t in (0, 0.2, 1, 2, 3)])
    (error, mean, spread, _), _ = aneurysm.fit(people, (0, 1, 2))
    assert (error, mean, spread) == pytest.approx((3, 2, 1.5), abs=0.3)


def test_far_scan_informs_rate_and_repeat_does_not():
    plan = aneurysm.planned((3.0, 1.5, 1.5, 0.0))
    assert plan["same-day repeat"]["rate_sd"] == plan["latest"]["rate_sd"] == 1.5
    assert plan["far"]["rate_sd"] < plan["near"]["rate_sd"] < 1.5
    assert plan["same-day repeat"]["reading_sd"] < plan["latest"]["reading_sd"]


def test_predictions_ignore_target_size():
    person = next(p for p in range(99) if held_out(p))
    scans = [(65, 40), (66, 41), (66.2, 43), (67.2, 44)]
    models = {"varied rate": {"params": [3, 1.5, 1.5, 0]}}
    rows = aneurysm.predictions({person: scans}, models)
    changed = aneurysm.predictions({person: [*scans[:-1], (67.2, 60)]}, models)
    assert rows[2] == changed[2]
    assert set(rows[2]["made"]) >= {"add near", "add far", "add both"}
    assert aneurysm.digest(rows) != aneurysm.digest(rows[:1])


def test_scoring_uses_the_target_reading():
    person = next(p for p in range(99) if held_out(p))
    people = {person: [(65, 40), (66, 41), (66.2, 43), (67.2, 46), (68.2, 47)]}
    models = {k: {"params": [3, 1.5, 1.5, 0]} for k in (*aneurysm.MODELS, "small only")}
    out = aneurysm.score(people, aneurysm.predictions(people, models))
    assert out["same_target"]["targets"] == 1
    assert out["same_target"]["scores"]["latest"]["observed_above"] == 1
    assert out["scans_without_target"]["at or above cutoff"] == [1, 1]
