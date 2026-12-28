from fractions import Fraction
from functools import cache
from itertools import product

import pytest
from history_capacity import batches, ceiling, matched, period, plans, shipments, trials, uncertain


def best(seed, delay, arrivals, survival=1):
    """Search all feasible choices using a queue of pending commissions."""

    @cache
    def visit(t, online, pending, stock):
        if t == len(arrivals):
            return 0
        stock += arrivals[t]
        values = []
        for k in range(min(stock, online) + 1):
            queue = (*pending, k)
            rest = visit(t + 1, online + queue[0], queue[1:], stock - k)
            values.append(online - k + survival * rest)
        return max(values)

    return visit(0, seed, (0,) * (delay - 1), 0)


def test_complete_small_schedules():
    n = 0
    for h in range(7):
        for arrivals in product(range(3), repeat=h):
            for delay in range(1, h + 2):
                for seed in range(3):
                    predicted = ceiling(seed, delay, arrivals)
                    assert predicted == best(seed, delay, arrivals)
                    assert predicted == batches(seed, delay, arrivals)["batches"]
                    n += 1
    assert n == 21324


def test_order_survival_against_whole_fleet():
    for p in [Fraction(n, 5) for n in range(6)] + [Fraction(1, 2)]:
        for h in range(6):
            for delay in [1, 2, 3]:
                value, _ = uncertain(h, delay, p)
                assert value == best(1, delay, [32] + [0] * (h - 1) if h else [], p)
    assert uncertain(6, 1, Fraction(1, 2))[1] == [False] * 6
    assert uncertain(6, 1, Fraction(1))[0] == 32


def test_lean_values_and_terminal_fleet():
    out = plans()
    assert list(out["plenty"].values()) == [32, 13, 9, 7, 6, 6]
    assert out["produce"]["lines_next_round"] == 16
    assert out["reinvest"]["lines_next_round"] == 64
    assert out["reinvest"]["batches"] == 0
    assert out["six_early"]["1"] == 22
    assert out["six_even"]["1"] == 16
    assert out["six_late"] == out["none"]


def test_invalid_clock():
    with pytest.raises(ValueError):
        batches(1, 0, [1])
    with pytest.raises(ValueError):
        uncertain(6, 2, Fraction(101, 100))


def row(n=1, day="31/03/2023", ship="X", status="Outbound", tons="1,123"):
    return {
        "Outbound Sequence": str(n),
        "Departure": day,
        "IMO": ship,
        "Status": status,
        "Tonnage": tons,
    }


def test_split_and_repeated_voyages():
    trips = shipments(
        [row(status="Outbound +", tons="1"), row(), row(2, tons="876"), row(3, "01/04/2023")]
    )
    summary, loads = period(trips, "2023-01-01", "2023-04-01")
    assert summary == {"tonnes": 2000, "departures": 2, "vessels": 1, "per_departure": 1000}
    assert loads == {"X": 1000}


@pytest.mark.parametrize(
    "bad",
    [
        [],
        [row(), row()],
        [row(2)],
        [row(status="Outbound +")],
        [row(tons="0")],
        [row(), row(status="Outbound +", ship="Y")],
        [row(), row(status="Outbound +", day="01/04/2023")],
    ],
)
def test_bad_manifests(bad):
    with pytest.raises(ValueError):
        shipments(bad)


def test_composition_and_deletion():
    result = matched(dict(a=1, b=4, c=3), dict(b=2, c=3, a=2, d=999))
    assert result["median_change"] == 0
    assert result["up"] == result["down"] == 1
    assert result["delete_one_range"] == [-1, 0.5]
    with pytest.raises(ValueError):
        matched(dict(a=1), dict(b=2))


def test_late_success_and_failed_exit():
    rows = [f"{i},300,0" if i <= 9 else f"{i},0,20" for i in range(1, 21)]
    assert trials(rows)["by_second"] == {"180": 0, "240": 0, "300": 9, "330": 9}
    with pytest.raises(ValueError):
        trials(rows[:-1])
    with pytest.raises(ValueError):
        trials(["1,300,20", *rows[1:]])
