from fractions import Fraction as Q

import pytest
from host_activity import PILOT, Traffic, measures
from host_follow import (
    allocation,
    excess_check,
    later,
    load_tests,
    quote_panel,
    score_row,
    transfer,
    variation,
)
from host_quotes import Item, Offer, choose, ordinary


def offer(name, p, area="US", up=100):
    return Offer(name, name, area, (), "fp", Q(p), up, None, False, False, False)


def item(*o, stamp=0, slug="m"):
    return Item(slug, "C", "anon", o, stamp, True)


def test_price():
    record = {
        "pricing": {"prompt": "0.000001", "completion": "0.000002", "request": ".0001"},
        "status": 0,
        "service_tier": None,
        "tag": "abc",
        "context_length": 5000,
        "max_completion_tokens": None,
        "max_prompt_tokens": 4000,
        "provider_name": "a",
        "quantization": "int8",
        "uptime_last_30m": "99",
        "supported_parameters": ["tools"],
    }
    z = ordinary(record, {})
    assert z.reliable and not z.verified and z.price == Q(61, 10000) and z.tools and not z.country
    for col, val in (
        ("status", 1),
        ("service_tier", "special"),
        ("tag", ""),
        ("context_length", 4999),
        ("max_prompt_tokens", 3999),
        ("max_completion_tokens", 999),
    ):
        assert ordinary(dict(record, **{col: val}), {}) is None
    with pytest.raises(ValueError):
        ordinary(dict(record, uptime_last_30m=105), {})


def test_reserve():
    known = set("ABC")
    a = item(offer("A", 8, up=None), offer("B", 9), offer("C", 10, "SG"))
    choice = choose(a, known)
    assert choice["cheap"] == [("A", "A")] and choice["recent"] == [("B", "B")]
    assert choice["pair"][1] == ("B", "B") and choice["cross"][1] == ("C", "C")
    b = item(offer("A", 11), offer("B", 50), offer("C", 10, "SG"), offer("D", 1), stamp=1799)
    data = quote_panel([a], [b], known)
    assert data["all"]["results"]["cheap"] == [1, 1, 0, 0, 0, 0]
    assert data["all"]["results"]["cross"] == [1, 1, 1, 1, 0, 0]
    assert data["fresh"]["n"] == 0 and data["common"]["n"] == 1
    assert later(1, 1800001) and not later(2, 1800001)
    assert not later(None, 2000000)


def test_stats():
    s = {
        "id": 5,
        "model_variant_permaslug": "m",
        "variant": "standard",
        "provider_name": "a",
        "provider_slug": "b",
        "stats": {
            "endpoint_id": 5,
            "request_count": 0,
            "window_minutes": 30,
            "throughput_window_minutes": 1440,
            "p50_throughput": 18,
        },
    }
    v = measures([s], "m")["a", "b"]
    assert v.requests == 0 and v.speed is None
    with pytest.raises(ValueError):
        measures([s, s], "m")
    with pytest.raises(ValueError):
        measures([s], "other")
    for patch in ({"endpoint_id": 8}, {"request_count": -1}, {"request_count": 1.5}):
        with pytest.raises(ValueError):
            measures([dict(s, stats=dict(s["stats"], **patch))], "m")


def test_allocation():
    scores = score_row([(1, 9, 3, 1), (1, 1, 2, 0), (2, 0, 5, 2)])
    assert scores["cheap"] == Q(1, 2) and scores["prior"] == Q(3, 5) and "speed" not in scores
    assert variation([Q(1, 3), Q(2, 3)], [1, 2]) == 0
    assert score_row([(1, 0, 3, 1), (2, 0, 1, 1)]) is None
    with pytest.raises(ValueError):
        variation([1], [1, 1])
    with pytest.raises(ValueError):
        variation([0, 0], [1, 1])


def test_counts():
    rows = [item(offer("A", 8), offer("B", 9), slug=t) for t in ("m", PILOT)]

    def view(date, a, b):
        return {
            i.slug: (
                date,
                {
                    (n, n): Traffic(t, Q(2), 30, "", "", t)
                    for n, t in zip("AB", (a, b), strict=True)
                },
            )
            for i in rows
        }

    early = view(0, 0, 5)
    late = view(1800000, 10, 5)
    assert allocation(rows, early, late)["use"]["n"] == 1
    assert allocation(rows, early, late, change=True)["use"]["n"] == 0
    assert allocation(rows, early, view(1799999, 10, 5))["use"]["n"] == 0
    base = transfer(rows, early, late)
    assert base["nonpilot"]["versions"] == 1 and base["common"]["versions"] == 2
    assert base["common"]["excess"] == 20 and base["common"]["miss"] == 10
    assert base["changed"]["positive"] == 0 and base["same"] == 2


def test_held_limits():
    ab = ("m", "a", "tag")
    bb = ("n", "b", "tag")
    origin = {ab: 3, bb: 4}
    end = {ab: 10, bb: 3}
    z = excess_check(origin, end, {"m": {"a", "b"}, "n": {"b"}})
    assert z["above"] == 1 and z["excess"] == 4 and z["miss"] == 0
    assert load_tests(10, 1, 10, 1, 0) == [False, True, True]
    assert load_tests(1, 0, 50, 0, 0) == [False, True, None]
    with pytest.raises(ValueError):
        excess_check({}, {}, {})
