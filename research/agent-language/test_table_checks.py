import pytest
from table_checks import Batch, call, finer, fit, predict, queues, structure
from table_scores import totals


def test_first_pass_cannot_see_outcomes():
    batch = Batch("page", 1, ["club#count", "a#2"], [("1", "club count", 1)])
    with pytest.raises(ValueError, match="visible"):
        predict(fit([batch]), [batch])
    assert call(0.45) is None and call(0.55) is None
    assert finer("alpha 4", structure(["name#n", "alpha#3", "beta#4"]))[1] is False
    assert finer("alpha 3", structure(["name#n", "alpha#3", "beta#4"]))[1] is True


def test_exact_queue_budget_and_confidence():
    scores = {i: (0.5 if i < 50 else 0.75, 0.2) for i in range(100)}
    q = queues(scores)
    assert all(len(set(q[k])) == 20 for k in ("split", "uncertain", "random"))
    assert sum(i >= 50 for i in q["split"]) == 4
    assert len(q["audit"]) == 5
    assert min(q["audit"]) >= 50
    result = totals([12, 55, 80], {12: 1, 55: 0, 80: 1}, scores, {55, 80})
    assert result["loss"] == 1.25
    assert result["fixed_confident"] == result["spoiled"] == 1
