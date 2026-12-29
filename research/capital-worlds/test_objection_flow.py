"""Pure network invariants and exhaustive small cuts."""

import random
from datetime import date, timedelta

import pytest
from objection_flow import Lot, Rate, allocate, compress, cut, frontier, summarize

START = date(2018, 5, 1)
MIDDLE = START + timedelta(days=4)
END = START + timedelta(days=8)


def test_each_order_possible_simultaneous_impossible():
    a = Lot(START, MIDDLE, ("A",), 3.0)
    schedule = [Rate("A", START, END, 1.0)]
    out = summarize([a, a], schedule)
    assert out["single_fail"] == 0 and out["compressed_jobs"] == 1
    assert out["common_ratio"] == pytest.approx(2 / 3)
    assert out["call_1"]["gap_t"] == 2
    assert out["call_0.09"]["gap_t"] == 0
    assert out["required_budget_multiple"] == 1.5
    b = Lot(MIDDLE, END, ("A",), 3.0)
    disjoint = summarize([a, b], schedule)
    assert disjoint["common_ratio"] == pytest.approx(4 / 3)


def test_one_delivery_many_bidders_and_reallocation():
    first = Lot(START, MIDDLE, ("A", "B"), 4)
    second = Lot(START, MIDDLE, ("A",), 4)
    rates = [Rate("A", START, END, 1), Rate("B", START, END, 1)]
    out = summarize([first, second], rates)
    assert out["common_ratio"] == 1 and out["call_1"]["covered_t"] == 8
    assert out["call_1"]["covered_by_site_t"] == {"A": 4, "B": 4}
    assert summarize([first], rates)["call_1"]["covered_t"] == 4


def test_no_plant_not_positive():
    lots = [Lot(START, END, (), 10), Lot(START, END, ("A",), 1)]
    out = summarize(lots, [Rate("A", START, END, 12)])
    assert out["common_ratio"] == 0 and out["max_uniform_t"] == 0
    assert out["call_1"]["covered_t"] == 1 and out["single_fail"] == 1
    assert out["certificate"]["capacity_t"] == 0


def test_changing_capacity_and_disconnected_shortfall():
    jobs = [Lot(START, MIDDLE, ("X",), 4), Lot(START, MIDDLE, ("Y",), 1)]
    limits = [Rate("X", START, MIDDLE, 0.5), Rate("X", MIDDLE, END, 2), Rate("Y", START, END, 10)]
    out = summarize(jobs, limits)
    assert out["common_ratio"] == 0.5 and out["certificate"]["plants"] == ["X"]
    assert out["call_1"]["gap_t"] == 2


def test_invalid_lots_or_duplicated_site_time():
    with pytest.raises(ValueError):
        Lot(END, START, ("A",), 1)
    with pytest.raises(ValueError):
        Rate("A", START, END, float("inf"))
    with pytest.raises(ValueError):
        compress([], [])
    a = Lot(START, MIDDLE, ("A",), 2)
    with pytest.raises(ValueError):
        compress([a], [Rate("A", START, END, 1), Rate("A", MIDDLE, END, 2)])
    with pytest.raises(ValueError):
        allocate(compress([a], []), -0.1)


def test_enumerate_every_cut_in_random_markets():
    gen = random.Random(924)
    times = [START + timedelta(days=i) for i in range(6)]
    for _ in range(140):
        sites = ("A", "B", "C")
        limits = [Rate(s, times[0], times[-1], gen.uniform(0, 10)) for s in sites]
        lots = []
        for _ in range(gen.randint(1, 8)):
            a, b = sorted(gen.sample(times, 2))
            route = tuple(s for s in sites if gen.random() < 0.55)
            lots.append(Lot(a, b, route, gen.uniform(1, 100)))
        instance = compress(lots, limits)
        n = len(instance.lots)
        total = sum(q.demand for q in lots)
        cuts = [cut(instance, [i for i in range(n) if mask & (1 << i)]) for mask in range(1, 2**n)]
        ideal = min(c / d for c, d in cuts)
        assert frontier(instance)["ratio"] == pytest.approx(ideal, abs=1e-8)
        for z in (0.05, 0.2, 1):
            primal = allocate(instance, z).served
            dual = min([z * total] + [c + (total - d) * z for c, d in cuts])
            assert primal == pytest.approx(dual, abs=1e-8)
