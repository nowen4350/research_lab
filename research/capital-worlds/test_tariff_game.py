"""Small checks with the repository's ordinary dependencies."""

import math
import subprocess
from pathlib import Path

import pytest
from tariff_game_inputs import Flows, annual, measures
from tariff_game_lock import HERE, digest, private


def test_private_paths_and_canonical_hash(tmp_path):
    path = private(HERE.parents[1] / ".local/fixture")
    assert path.name == "predictions.json.gz"
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    subprocess.run(
        ["git", "check-ignore", "--quiet", path.relative_to(HERE.parents[1])],
        cwd=tmp_path,
        check=True,
    )
    # Full QA puts tmp_path inside .local. Test the actual boundary in both modes.
    with pytest.raises(ValueError):
        private(HERE.parents[1] / ".local" / ".." / "results")
    with pytest.raises(ValueError):
        private(HERE.parents[1].parent)
    with pytest.raises(ValueError):
        private(Path(__file__).parent)
    assert digest({"b": 0, "a": [1, 2]}) == digest({"a": [1, 2], "b": 0})
    with pytest.raises(ValueError):
        digest([math.nan])


def test_flow_direction_units_and_missing_weights():
    a = Flows()
    a.update(b"842", b"156", 80, b"40")
    a.update(b"842", b"392", 20, b"50")
    a.update(b"392", b"156", 20, b"10")
    a.update(b"156", b"842", 15, b"1")
    a.update(b"392", b"842", 5, b"NA")
    b = Flows()
    b.update(b"392", b"156", 100, b"NA")
    x = [math.log1p(80), math.log(2), 1, 0.8, 0.8, 0, 0.8, 0.5]
    stats = measures(x, a, b)
    assert stats["reverse"] == [0.75, None]
    assert stats["change"][-3:] == [0, 1, 1]
    assert stats["p"] == pytest.approx(0.1 + 0.7 * (0.8 + 10 / 11 + 0.5) / 3)
    assert stats["v"] == pytest.approx((math.sqrt(0.65) + math.log(81) / math.log(100001)) / 2)
    b.missing = False
    b.tonnes = 32
    complete = measures(x, a, b)
    assert complete["change"][-3] == pytest.approx(math.log(3))
    assert complete["p"] == pytest.approx(0.1 + 0.7 * (0.8 + 10 / 11 + 0.25) / 3)
    with pytest.raises(ValueError, match="No later trade"):
        annual(None, 2019)


def test_zero_outside_suppliers_are_distinct_from_missing():
    a = Flows(bilateral=100000, exports=100000)
    x = [math.log1p(100000), 0, 1, 1, 1, 0, 1, 1]
    m = measures(x, a, Flows())
    assert m["v"] == pytest.approx(1)
    assert m["change"][-3:] == [0, 0, 1]
    assert 0.1 <= m["p"] <= 0.8
    x[1] = 100
    with pytest.raises(ValueError, match="original"):
        measures(x, a, Flows())


def test_delay_and_box_against_all_corners():
    from itertools import product

    from tariff_game_decision import classify, interval, joint

    for cost in product(range(4), repeat=3):
        a, d, f = cost
        for error in (0, 0.125, 0.25, 0.5):
            corners = list(product(*((x - error, x + error) for x in cost)))
            lo, hi = interval(cost, error=error)
            assert (lo, hi) == joint(corners)
            assert (lo <= hi) == (2 * d + 4 * error <= a + f)
            assert (classify(cost, error) == "reject") == all(2 * y > x + z for x, y, z in corners)
            assert interval(cost, error=error, outside=False) == (-math.inf, hi)
        for benefit in range(-10, 11):
            lo, hi = interval(cost)
            assert (lo <= benefit <= hi) == (benefit / 2 - d >= max(-a, benefit - f))
    with pytest.raises(ValueError):
        interval([0, 1, 2], error=-1)
    with pytest.raises(ValueError):
        joint([])


def test_fixed_total_against_enumeration():
    from itertools import product
    from random import Random

    from tariff_game_decision import reallocate

    rng = Random(301)
    for n in range(1, 7):
        feasible = [u for u in product(range(3), repeat=n) if sum(u) == n]
        for _ in range(12):
            costs = [[rng.randrange(20) for _ in range(3)] for _ in range(n)]
            gain, exchanges = reallocate(costs)
            best = max(
                (sum(c[1] - c[k] for c, k in zip(costs, u, strict=True)), -u.count(0))
                for u in feasible
            )
            assert (gain, -exchanges) == best
            assert (gain > 0) == any(
                c[0] + d[2] < c[1] + d[1]
                for i, c in enumerate(costs)
                for j, d in enumerate(costs)
                if i != j
            )


def test_width_and_menu():
    from tariff_game_decision import disagreement

    assert disagreement([1, 0, 1], [0, 0, 0]) == pytest.approx(4)
    assert disagreement([1, 0, 1], [0, 0, 0], outside=False) == pytest.approx(2)
    assert disagreement([1, 2, 1], [1, 3, 1]) == 0


def test_published_aggregates_and_lock():
    from tariff_game import validate
    from tariff_game_lock import RESULTS

    from data.evidence import read

    result = read(RESULTS)
    validate(result)
    assert result["forecast"]["sector"]["primary"]["gain"] < 0
    result["forecast"]["industry"]["models"]["family"]["loss"] += 0.01
    with pytest.raises(ValueError, match="Inconsistent"):
        validate(result)
    result = read(RESULTS)
    result["policy"]["low"]["neither"] += 1
    with pytest.raises(ValueError, match="partition"):
        validate(result)
    result["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="lock"):
        validate(result)


def test_prediction_check_rejects_changed_payload(tmp_path, monkeypatch):
    import json

    import tariff_game_lock as lock

    seal = tmp_path / "mock.json"
    monkeypatch.setattr(lock, "SEAL", seal)
    bundle = {
        "rows": [{"hs": "000001"}],
        "labels": [1],
        "diagnostics": {"ok": 1},
        "indices": [0.0],
        "costs": [1.1],
        "predictions": [[0.1, 0.8, 0.1]],
    }
    seal.write_text(json.dumps(lock.receipt(bundle)))
    lock.check(bundle)
    for k in bundle:
        with pytest.raises(ValueError):
            lock.check({**bundle, k: []})


def test_exclusion_annex_and_partial_scope():
    from tariff_game_grants import parse

    # Repeated national code with narrower descriptions must not collapse yet.
    text = "序号 EX\n1 ex 00000001 partial\n2 EX 00000001 other\n3 12345678 whole"
    assert parse(text, 3) == [("00000001", True), ("00000001", True), ("12345678", False)]
    for broken in ("", "1 ex 000000001", "1 12345678\n3 00000001", "2 00000001"):
        with pytest.raises(ValueError):
            parse(broken, 1 if "\n" not in broken else 2)


def test_exclusion_pairs_match_presence_and_chapter():
    from tariff_game_grants import ranks

    rows = [
        {"hs": f"{h}000{i}", "history": [n, 0, 0, 0, 0, 0]}
        for i, (h, n) in enumerate([(11, 1), (11, 2), (11, 0), (12, 1), (12, 1)])
    ]
    scores = {"pt": [5, 6, 9, 3, 3], "p": [5, 2, 1, 3, 3], "value": [4, 2, 1, 7, 3]}
    result = ranks(rows, range(5), {0, 3}, scores, matched=True)
    assert result["pairs"] == 2 and result["products"] == 4
    assert result["pooled"] == {"pt": 0.25, "p": 0.75, "value": 1}
    assert result["omit_advantage"]["value"] == [-1, -0.5]
    assert ranks(rows, range(5), {0, 3}, scores, matched=False)["pairs"] == 6
    assert ranks(rows, range(5), {2}, scores, matched=True)["pairs"] == 0


def test_exclusion_receipt_and_coverage():
    from tariff_game_challenge import RESULT, validate

    from data.evidence import read

    current = read(RESULT)
    validate(current)
    assert current["awards"]["second"]["matched"]["pairs"] == 2208
    current["restarts"]["max_objective_gap"] = 0.1
    with pytest.raises(ValueError, match="Unstable"):
        validate(current)
    current = read(RESULT)
    current["awards"]["first"]["positive"] += 1
    with pytest.raises(ValueError, match="population"):
        validate(current)


def test_lottery_bounds_are_nested_and_use_four_errors_per_pair():
    from tariff_game_challenge import RESULT, validate

    from data.evidence import read

    current = read(RESULT)
    table = current["estimates"]["lotteries"]
    assert table["base"]["common"]["critical_error"] > 0.001
    assert table["common_scenarios"]["all"]["critical_error"] < 0.001
    assert table["base"]["product"]["maximum"] > 0
    assert table["base"]["after"]["maximum"] == 0
    table["base"]["after"]["maximum"] = 1
    with pytest.raises(ValueError, match="flexibility"):
        validate(current)
    table["base"]["after"]["maximum"] = 0
    table["base"]["family"]["critical_error"] = 0
    with pytest.raises(ValueError, match="bound"):
        validate(current)


def test_conditional_coverage_and_criterion():
    from tariff_game_challenge import ALLOCATION, check_allocation

    from data.evidence import read

    result = read(ALLOCATION)
    check_allocation(result)
    r = result["all"]
    assert (
        r["models"]["pressure"]["sector"]
        < r["models"]["game"]["sector"]
        < r["models"]["family"]["sector"]
    )
    assert not r["stable_advantage"]
    r["stable_advantage"] = True
    with pytest.raises(ValueError, match="criterion"):
        check_allocation(result)
    r["stable_advantage"] = False
    result["varied"]["listed"] += 1
    with pytest.raises(ValueError, match="partition"):
        check_allocation(result)


def test_linked_date_example_and_error_thresholds():
    from tariff_game_decision import choose, interval
    from tariff_game_lock import RESULTS

    from data.evidence import read

    known = read(RESULTS)["policy"]["known"]
    reactive, frozen = known["mean_cost"]
    assert [choose(c, 0.006) for c in (reactive, frozen)] == [0.5, 1]
    lo, hi = interval(reactive)
    assert (hi - lo) / 8 == pytest.approx(0.000437, abs=5e-7)
    assert min(0.006 - lo, hi - 0.006) / 4 == pytest.approx(0.000254, abs=5e-7)
    assert known["all"]["different_for_some_b"] == known["n"] == 274
    assert known["nonnegative"] == [
        known[k] + known["both"] for k in ("responsive_only", "frozen_only")
    ]
