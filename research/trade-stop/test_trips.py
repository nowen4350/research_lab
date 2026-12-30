"""Independent arithmetic, negative checks, and the published delivery example."""

import itertools
import json

import pytest
import trips
import trips_contest
import trips_range
import trips_report
import trips_sat

CLOSE = trips_range.CLOSE


def test_saved():
    trips_report.check(json.loads(trips_report.RESULT.read_text()))
    trips_sat.check(json.loads(trips_sat.SAVED.read_text()))


def test_two_sizes():
    for d, expected in [(26, 33), (27, 36), (36, None)]:
        row = (7, 4, 9, 5, 5, 5, 5, d)
        assert trips.sweep(row) == trips.direct(row) == expected
    assert [trips.brute_width((7, 4, u, 5, 5, 5, 5, 27)) for u in [8, 9, 10]] == [5, 4, 1]


def test_independent_counts():
    for row in itertools.islice(trips.grid(), 0, None, 173):
        assert trips.direct(row) == trips.sweep(row) == trips.sweep(trips.normalize(row))


def test_allowance():
    for k in [0, 1, 77, 10**50]:
        row = (4, 7, 4 * k + 3, 7 * k + 5, 7, 7, 7, 28)
        assert trips_range.oracle(row, 28 * k + 20) == (3, 3)
        assert trips_range.oracle(row, 28 * k + 21) == (0, 3)


def test_steps():
    price = trips.sweep(CLOSE)
    assert price == 79431
    assert trips_range.oracle(CLOSE, price + 5) == (323, 357)
    assert trips_range.oracle(CLOSE, price + 6) == (289, 357)
    assert trips_range.oracle(CLOSE, price + 13) == (289, 365)
    assert trips_report.assess(CLOSE, [6, 201], price) == "gap"
    assert trips_report.assess(CLOSE, [116, 23], price) == "exact"


@pytest.mark.parametrize("z", [(0, 0), (0, 497), (-1, 303), (116, 35), (0, 210), None, (True, 234)])
def test_bad_plan(z):
    with pytest.raises(ValueError):
        trips_report.assess(CLOSE, z, 79431)


def test_every_boolean_assignment():
    # X and Y caps up to two. Decode every bit assignment, including inconsistent chains.
    n = 0
    for a, b, u, v in [(1, 3, 1, 4), (3, 1, 4, 1), (2, 2, 5, 5)]:
        for x, y in itertools.product(range(3), repeat=2):
            for t, d, cash in [(0, 0, 0), (1, 3, 3), (2, 2, 5), (3, 4, 7), (1, 4, 10)]:
                row = trips.normalize((a, b, u, v, t, x, y, d))
                f = trips_sat.formula(row, cash)
                ids = sorted({abs(i) for p in f for i in p})
                models = set()
                for signs in itertools.product([-1, 1], repeat=len(ids)):
                    lits = {i * s for i, s in zip(ids, signs, strict=True)}
                    if trips_sat.models(f, lits):
                        models.add(frozenset(lits))
                    n += 1
                expected = {
                    frozenset(trips_sat.as_literals(row, (i, j)))
                    for i in range(row[5] + 1)
                    for j in range(row[6] + 1)
                    if i + j <= t
                    and row[0] * i + row[1] * j >= d
                    and row[2] * i + row[3] * j <= cash
                }
                assert models == expected
    assert n == 11760


def test_damaged_samples():
    with pytest.raises(ValueError):
        list(trips_contest.samples("<pre>none</pre>"))
    for bad in ("1 0", "3 3", "0 7", "", "2 2\n2 2"):
        with pytest.raises(ValueError):
            trips_contest.validate([((3, 2, 1, 0, 0, 0), 2)], bad)


def test_disallow_timing_edits():
    record = json.loads(trips_report.RESULT.read_text())
    record["timing"]["groups"][0]["methods"]["lean_blocks"]["median_us"] = 0
    with pytest.raises(ValueError, match="timing"):
        trips_report.check(record)
    with pytest.raises(ValueError):
        trips_report.microseconds([8] * 6, 1)


def test_reject_insufficient_inputs(tmp_path):
    for k in json.loads(trips_report.INPUTS.read_text())["files"]:
        (tmp_path / k).write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash"):
        trips_report.verify_inputs(tmp_path)


def test_reject_edited_plan(tmp_path):
    for name in ("grid", "varied"):
        (tmp_path / (name + ".out")).write_text("1 -\n")
    with pytest.raises(ValueError, match="digest"):
        trips.score(tmp_path)
    with pytest.raises(ValueError, match="illegal"):
        trips.parse(CLOSE, "233 116 23 79430")
