from fractions import Fraction as F

import pytest
from leadtime import Route, examples


def test_completion_includes_deadline():
    routes = dict(examples())
    for route in routes.values():
        assert route.late(route.first() - 1) == 1
        assert route.late(route.first()) == route.reject
        assert sum(route.late(t) for t in range(1000)) == pytest.approx(float(route.mean()))
    assert routes["far"].mean() < routes["near_busy"].mean()
    assert routes["far"].late(50) == F(1, 25)
    assert routes["far_return"].late(50) == F(1, 5)


def test_instant_and_impossible():
    assert Route(0, 0, 0, 0, 0, F(1, 2)).late(0) == 0
    with pytest.raises(ValueError):
        Route(1, 1, 1, 1, 1, F(1))
