import pytest
from row_lookup import verify
from row_scores import bootstrap, totals

ROWS = ["artist#country#wins", "alice#france#4", "brian#canada#12"]


@pytest.mark.parametrize(
    ("claim", "operation", "answer"),
    [
        ("alice recorded 4 wins", "named", 1),
        ("alice recorded 12 wins", "named", 0),
        ("brian had 2", "single", 0),
        ("alice had the most wins", "extreme", 0),
        ("brian had the most wins", "extreme", 1),
        ("brian represented canada", "pair", 1),
        ("alice represented canada", "pair", 0),
        ("alice did not have 12 wins", "defer", None),
        ("alice had 4.5 wins", "defer", None),
        ("alice had 4 wins and brian had 12", "defer", None),
    ],
)
def test_binding(claim, operation, answer):
    assert verify(ROWS, claim) == (operation, answer)


def test_ambiguous_anchor_and_column():
    assert verify(ROWS + ["alice#canada#12"], "alice had 4 wins") == ("defer", None)
    more = [s + "#" + n for s, n in zip(ROWS, ("ties", "3", "1"), strict=True)]
    assert verify(more, "alice had 3") == ("defer", None)
    assert verify(more, "alice had 3 ties") == ("named", 1)


def test_deferred_cost_and_page_unit():
    assert totals([(None, 0), (1, 1), (1, 0)])["losses"] == [1.1, 1.25, 1.5]
    assert bootstrap({"one": [-0.5, 2]}) == [-0.25] * 3
