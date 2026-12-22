import pytest
from flights import DESTINATIONS
from switch_scores import OTHERS
from years import YEARS, compare, run


def test_equal_month_weight_and_omission():
    scores = {}
    for y in YEARS:
        table = {}
        for d in ("none", *DESTINATIONS):
            m = -9 if y == "2020" else 1
            table[d] = {k: [m, m - 1, m + 1] for k in OTHERS}
            table[d]["n"] = 10 if y == "2020" else 100
        scores[y] = {"advantage_per_100_by_omission": table}
    result = compare(scores)["none"]["value"]
    assert result["mean"] == 0 and result["without_2020"] == 1
    assert result["wins"] == 9 and result["low_wins"] == 0
    scores.pop("2020")
    with pytest.raises(ValueError, match="ten years"):
        compare(scores)


def test_all_commitments_checked_before_scoring(tmp_path, monkeypatch):
    monkeypatch.setattr("years.prepare", lambda *args, **kwargs: ({}, {}))
    monkeypatch.setattr("years.observe", lambda *args: pytest.fail("Unexpected scoring"))
    with pytest.raises(ValueError, match="Frozen predictions"):
        run(tmp_path)
