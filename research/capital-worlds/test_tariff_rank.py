"""Exercise ranking, inverse decisions, family grouping and exception certificates."""

import json
from fractions import Fraction as F
from itertools import combinations, product

import pytest
import tariff_rank as rank
import tariff_score as s


def row(hs, trade=0, exposure=0, hit=0):
    return {
        "hs": hs,
        "hit": hit,
        "exposure": exposure,
        "scores": {"trade": trade, "main": trade, "politics": trade + exposure},
    }


def test_training_chapters_and_comparison_menu():
    rows = [row("010101"), row("010102", hit=1), row("020101"), row("010103", hit=1)]
    assert rank.pairs(rows) == [([1, 3], [0])]
    targets, c = s.resolve(rows, {"01010101", "01010201"}, {"01010202", "01010301"})
    assert c["sample"] == {"named": 3, "early": 2, "deferred_only": 1, "both": 1}
    assert not s.matched(targets, "named", False)
    assert list(s.matched(targets, "timing", True)) == [("01", 1)]
    with pytest.raises(ValueError, match="Duplicate"):
        s.resolve(rows, {"01010101"}, {"01010101"})


def test_equal_chapters_ties_and_historical_matching():
    groups = {
        ("01", 0): ([row("010001", 1)], [row("010002"), row("010003")]),
        ("01", 1): ([row("010004", 1, hit=1)], [row("010005", 1, hit=1)]),
        ("02", 0): ([row("020001", 0, 3)], [row("020002", 1)]),
    }
    result = s.evaluate(groups)
    assert result["equal"]["trade"] == pytest.approx(5 / 12)
    assert result["pooled"]["trade"] == 5 / 8
    assert result["equal"]["previous"] == 0.5
    assert result["vs_trade"]["omit_one"] == [0, 1]
    assert s.inverse(groups)["ceiling"] == result["equal"]["politics"]


def test_common_bonus_at_crossings_and_between_them():
    values = list(product(range(3), repeat=2))
    # With integer differences of magnitude at most 2, the only positive
    # crossings are 1/2, 1, 2. Check all open intervals and their endpoints.
    grid = [F(n, 4) for n in [0, 1, 2, 3, 4, 6, 8, 9]]
    for a, b, c in product(values, repeat=3):
        yes = [row("010101", *a)]
        no = [row("010102", *b), row("010103", *c)]
        result = s.inverse({("01", 1): (yes, no)})

        scores = [[s.margin(a[0] + w * a[1], t + w * e) for t, e in [b, c]] for w in grid]
        assert result["ceiling"] == max((2 + sum(r)) / 4 for r in scores)
        assert result["feasible_separately"] == any(min(r) >= 0 for r in scores)


def test_one_common_bonus_can_fail_despite_separate_fits():
    # First pair needs w >= 2, second needs w <= 1.
    groups = {
        ("01", 0): ([row("010101", 0, 1)], [row("010102", 2)]),
        ("02", 0): ([row("020101", 1)], [row("020102", 0, 1)]),
    }
    result = s.inverse(groups)
    assert result["feasible_separately"] == 2
    assert result["ceiling"] == 0.5


def test_seal_detects_modified_ranking(monkeypatch, tmp_path):
    path = tmp_path / "seal"
    monkeypatch.setattr(rank, "SEAL", path)
    rows = [row("010101")]
    stub = {
        "sample": {"products": 1},
        "sha256": rank.hashlib.sha256(rank.encode(rows)).hexdigest(),
        "files": rank.hashes(),
    }
    path.write_text(json.dumps(stub))
    rank.check(stub, rows)
    rows[0]["scores"]["trade"] += 1
    with pytest.raises(ValueError, match="seal"):
        rank.check(stub, rows)


def test_family_expectation_and_indivisible_errors():
    hs = ["010101", "010102", "010201", "010202", "020101", "020102", "020201", "020202"]
    rows = [dict(row(h), named=int(i in (0, 1, 4, 6))) for i, h in enumerate(hs)]
    data = s.family_test(rows, dict.fromkeys(hs, 1))
    assert data["pairs"] == 4 and data["same"] == 2
    assert data["expected"] == pytest.approx(1 / 3)
    assert data["minimum_errors_if_indivisible"] == 2
    assert data["exceptions"]["swaps"] == 2
    assert data["exceptions"]["violations"] == 0


def test_disjoint_pairs_against_every_three_by_three_graph():
    vertices = range(6)
    covers = [set(c) for k in range(4) for c in combinations(vertices, k)]
    for bits in product([False, True], repeat=9):
        edges = {i: [3 + j for j in range(3) if bits[3 * i + j]] for i in range(3)}
        pairs, marks = s.certificates(edges)
        best = next(c for c in covers if all(i in c or j in c for i in edges for j in edges[i]))
        assert len(pairs) == len(marks) == len(best)


def test_exceptions_need_the_same_product_group_and_history():
    rows = [
        dict(row(h, t, e), named=int(i == 0))
        for i, (h, t, e) in enumerate(
            [
                ("010101", 1, 1),
                ("010102", 2, 1),
                ("010103", 4, 2),
                ("010104", 3, 0),
                ("010105", 2, 1),
                ("010201", 2, 1),
            ]
        )
    ]
    sig = {r["hs"]: int(i == 4) for i, r in enumerate(rows)}
    assert s.swaps(rows, sig) == {
        "swaps": 3,
        "violations": 2,
        "families_with_violations": 1,
        "disjoint": 1,
        "cover": 1,
    }


def test_saved_results():
    data = json.loads(s.RESULTS.read_text())
    s.validate(data)
    assert data["matched"]["named"]["pairs"] == 63866
    assert not data["matched"]["named"]["vs_trade"]["passes"]
    detailed = data["exploratory"]["annex_counts"]
    assert detailed["same"] == 2447 and detailed["pairs"] == 2863
    for sample in data["exploratory"].values():
        bounds = sample["exceptions"]
        assert bounds["swaps"] == sample["pairs"] - sample["same"]
        assert 0 < bounds["disjoint"] == bounds["cover"] <= bounds["violations"]
    data["cross"]["previous"]["early"] += 1
    with pytest.raises(ValueError, match="Margins"):
        s.validate(data)
