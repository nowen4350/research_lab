"""Exact calendar offsets including year changes."""

import pytest
from retaliation_dispatch import calendar, previous


def test_lags_and_year_edges():
    assert previous(202501, 1) == 202412
    assert previous(202402, 3) == 202311
    assert previous(202405, 0) == 202405
    with pytest.raises(ValueError):
        previous(202413, 2)
    with pytest.raises(ValueError):
        previous(202303, -1)
    x = calendar(["k"], {("k", 202211): 8, ("k", 202212): 13, ("k", 202301): 17})
    assert [r["k"][0] for r in x.values()] == [34, 26, 16, 0, 21, 8]
    assert x["same"]["k"][1] == 0
    assert x["two"]["k"][2] == 34
