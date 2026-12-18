from itertools import product
from math import factorial

import pytest
from review import EMPTY, MODELS, N, answers, difference, planner, reduction, summary, weight


@pytest.mark.parametrize(
    ("model", "total", "optimum", "random"),
    [
        ("independent_half", 512, "387/64", "235/32"),
        ("independent_tenth", 10**N, "4437239/1000000", "21788589/3500000"),
        ("shared_uniform_rate", factorial(N + 1), "3263/630", "26833/3969"),
    ],
)
def test_all_possible_assessments(model, total, optimum, random):
    solve = planner(model)
    start = solve(EMPTY)
    assert start.mass == total
    assert summary(start, N) == dict(
        possible_net=[-3, 4],
        shortest=4,
        minimax=9,
        expected_adaptive=optimum,
        expected_random=random,
        done=False,
    )
    assert start.ask in range(5)
    cost = 0
    for bits in product([0, 1], repeat=N):
        state = list(EMPTY)
        while (plan := solve(tuple(state))).ask is not None:
            i = plan.ask
            assert state[i] is None and plan.low <= 0 < plan.high
            state[i] = bits[i]
        assert plan.low <= difference(bits) <= plan.high
        assert (plan.low > 0) == (difference(bits) > 0) == (plan.high > 0)
        cost += weight(sum(bits), model) * (N - state.count(None))
    assert cost == start.optimal_cost
    solve.cache_clear()


def test_four_agreeing_reviews_settle_sign_not_margin():
    solve = planner(MODELS[0])
    for answer in (0, 1):
        assert solve((answer,) * 3 + EMPTY[3:]).ask is not None
        result = solve((answer,) * 4 + EMPTY[4:])
        assert result.ask is None and result.low < result.high
        assert (result.low > 0) == (answer == 0)
    solve.cache_clear()


def test_bind_to_invented_cases_and_catch_incorrect_mapping():
    cases = []
    grades = {}

    def case(old, new):
        i = len(cases)
        cases.append(dict(year=2020, topic=i, orders=dict(summary=old, question=new)))
        grades[2020, i] = {10: 0, 20: 2}

    for _ in range(5):
        case([1], [10])
    case([1], [2, 1])
    case([1, 2], [1])
    for _ in range(3):
        case([10], [20])
    case([3, 4], [4, 3])
    case([10, 1, 20], [2, 20])
    keys = reduction(cases, grades)
    assert keys == [(2020, i, 1) for i in range(5)] + [
        (2020, 5, 2),
        (2020, 5, 1),
        (2020, 6, 2),
        (2020, 6, 1),
    ]
    row = dict(year=2020, topic=5, pmc=1, definite=False)
    assert answers(keys, [row]) == EMPTY[:6] + (0, None, None)
    for data in (
        row,
        [row, row],
        [row | {"pmc": 55}],
        [row | {"definite": "no"}],
        [row | {"definite": None}],
    ):
        with pytest.raises(ValueError):
            answers(keys, data)
    case([10], [20])
    with pytest.raises(ValueError, match="disagrees"):
        reduction(cases, grades)
    case([4], [5])
    with pytest.raises(ValueError, match="Unexpected"):
        reduction(cases, grades)
