"""Compare the review decision and probability interval with small enumerated cases."""

import itertools
import json
import math
from fractions import Fraction

import funding_review
import grade_review as score
import pytest


def test_quantiles_match_every_possible_small_review():
    count = 0
    for n in range(1, 10):
        for hits in range(n + 1):
            population = [int(i < hits) for i in range(n)]
            for k in range(1, n + 1):
                draws = sorted(map(sum, itertools.combinations(population, k)))
                expected = [draws[math.ceil(Fraction(a * len(draws), 40)) - 1] for a in (1, 39)]
                assert score.interval(n, hits, k) == expected
                count += 1
    assert count == 330
    with pytest.raises(ValueError, match="budget"):
        score.interval(1, 0, 2)


def test_brier_errors_and_missing_date_bound():
    choices = {
        "forecasts": [[i, 0, int(i < 2), 1] for i in range(4)],
        "pooled": [1, 2],
        "grouped": [0, 1],
        "largest": [1, 2],
    }
    result = score.score(choices, {0, 1}, {0, 3}, 2)
    assert not result["success"]
    assert result["probabilities"]["grouped"] == {"mean": 0.5, "brier": 0.0}
    assert result["probabilities"]["pooled"]["brier"] == 0.25
    assert result["grouped"] == {"hits": 2, "possible_losses": 1, "gain_over_uniform": 1.0}
    assert result["largest"]["possible_losses"] == 0
    assert result["overlap"] == 1
    with pytest.raises(ValueError, match="outside"):
        score.score(choices, {5}, set(), 2)
    with pytest.raises(ValueError, match="selection"):
        score.score(dict(choices, largest=[1, 1]), set(), set(), 2)


def test_both_decision_thresholds_are_required():
    choices = {
        "forecasts": [[i, 0, 1, 2] for i in range(20)],
        "pooled": [1, 2],
        "grouped": list(range(10)),
        "largest": list(range(10)),
    }
    hits = set(range(10))
    assert score.score(choices, hits, set(), 10)["success"]
    assert not score.score(choices, hits | {11}, set(), 10)["success"]
    choices["forecasts"].extend([[i, 0, 1, 2] for i in range(20, 30)])
    choices["grouped"][0] = 10
    result = score.score(choices, hits, set(), 10)
    assert result["grouped"]["gain_over_uniform"] > 5 and not result["success"]


def test_changed_commitment_stops_before_scoring(monkeypatch, tmp_path):
    class FakeDB:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    def fake_missing(db, year, h):
        if year == 2019:
            assert h == 2
        return {f"R01AA{i:06}": 0 for i in range(711 if h == 2 else 155)}

    ref = json.loads((score.HERE / "fy2016-v1.json").read_bytes())
    monkeypatch.setattr(funding_review.catalog, "connect", FakeDB)
    monkeypatch.setattr(funding_review, "bind", lambda *a, **kw: (ref, b""))
    monkeypatch.setattr(funding_review, "attach_years", lambda *a: None)
    monkeypatch.setattr(funding_review, "missing", fake_missing)
    _, seal = funding_review.plan(tmp_path)
    seal["choices_sha256"] = "0" * 64
    bad = tmp_path / "changed.json"
    bad.write_text(json.dumps(seal))
    monkeypatch.setattr(score, "SEAL", bad)
    monkeypatch.setattr(score, "bind", lambda *a, **kw: pytest.fail("Outcome accessed"))
    with pytest.raises(ValueError, match="Stop before scoring"):
        score.grade(tmp_path)
