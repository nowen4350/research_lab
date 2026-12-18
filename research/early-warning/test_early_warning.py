"""Offline tests use aggregate counts and fictional depots."""

import json
from fractions import Fraction as F
from itertools import pairwise, product

import pytest
import screen
import spillover
from check import allocations, bounds, check, cohorts, possible
from routing import State, evaluate, model, planner, predictive
from transfer import envelope, mixture, optimize


def test_every_population_through_ten():
    assert check(10) == 506
    assert possible(10)[10, 7, 4] == list(range(-4, 4))
    with pytest.raises(ValueError, match="between"):
        bounds(10, 11, 4)
    with pytest.raises(ValueError, match="disagree"):
        check(1, {})


def test_spillover_counts_and_vehicle_schedules():
    assert spillover.verify(10) == (2431, 5005, 440)
    for n in range(11):
        for s, m in product(range(n + 1), repeat=2):
            assert spillover.interval(n, s, m, 0) == bounds(n, s, m)
            assert spillover.interval(n, s, m, n) == (-s, n - s)
    assert spillover.interval(4, 3, 1, 0, 0) == (0, 1)
    assert spillover.interval(4, 3, 1, 3, 0) == (-3, 1)
    assert spillover.schedules(3, 3, 3) == ([-2, -1, 0], [-2, 0])
    assert spillover.schedules(3, 3, 2) == ([-2, -1, 0], [0])
    assert spillover.schedules(3, 1, 3) == ([0], [0])
    with pytest.raises(ValueError, match="overlap"):
        spillover.interval(4, 3, 2, 1, 0)
    with pytest.raises(ValueError, match="spillover enumeration"):
        spillover.verify(2, spill=[])
    with pytest.raises(ValueError, match="vehicle enumeration"):
        spillover.verify(2, vehicle=[])
    with pytest.raises(ValueError, match="vehicle enumeration"):
        spillover.verify(0)


def test_site_limits_and_overlap():
    for a, b, c, d in product(range(5), repeat=4):
        # Independent enumeration, including zero and impossible totals.
        for n in range(10):
            actual = allocations([a, b], [c, d], n)
            assert actual == [
                [k, n - k] for k in range(n + 1) if k <= a and k <= c and n - k <= b and n - k <= d
            ]
            assert bool(actual) == (n <= min(a, c) + min(b, d))
    earlier, cited = cohorts()
    assert earlier[0] == 15 and len(earlier[1]) == 20
    assert cited == [16, []]
    with pytest.raises(ValueError):
        allocations([1], [1, 2], 1)
    with pytest.raises(ValueError):
        allocations([1, -1], [1, 2], 1)


def test_predictive_and_adaptive_linkage():
    assert sum(predictive((3, 1), x) for x in range(5)) == 1
    separate, shared = model(shared=False), model(shared=True)
    for m in (separate, shared):
        assert len(m.worlds) == 500
        policy = planner(m)
        assert policy(State(1)) == "keep"
        assert policy(State(2)) == "link"
        assert policy(State(2).observe("link", "1")) == "pilot"
        assert policy(State(2).observe("link", "4")) == "keep"
        score = evaluate(m, 2, policy)
        assert (score.net, score.questions) == (F(13, 168), F(4, 3))
        assert evaluate(m, 2, planner(m, greedy=True)).net == 0
    assert evaluate(separate, 3, planner(shared)).net == F(1941, 39200)
    assert evaluate(shared, 3, planner(shared)).net == F(8083, 98000)


def test_policy_switches_and_fixed_payoffs():
    a, b = model(shared=False), model(shared=True)
    winners = envelope(a, b)
    edges = [F(0), *(u.crossing(v) for u, v in pairwise(winners)), F(1)]
    assert edges == [
        0,
        F(109, 665),
        F(1039, 1610),
        F(104, 161),
        F(47, 70),
        F(3406, 3745),
        F(13, 14),
        1,
    ]
    for (low, high), w in zip(pairwise(edges), winners, strict=True):
        assert low < high
        mid = (low + high) / 2
        assert optimize(a, b, mid, 3) == w
        v = mixture(a, b, mid)
        assert evaluate(v, 3, planner(v)).net == w.value(mid)
    assert envelope(a, b, budget=1)[0].separate == 0


def test_registry_screen_counts_and_review_coverage():
    reference = json.loads((screen.HERE / "registry-results.json").read_bytes())
    reviewed = (screen.HERE / "contrasts.md").read_text()
    assert sum(reference["counts"].values()) == reference["records"] == 50
    assert len(reference["randomized"]) == 8
    assert all(f"[{i}]" in reviewed for i in reference["randomized"])
    assert not any(r["registry_results"] for r in reference["randomized"].values())
    records = reference["randomized"].values()
    assert sum(r["background_references"] for r in records) == 9
    linked = [pair for r in records for pair in r["other_references"]]
    assert len(linked) == 3
    assert all(kind == "DERIVED" and f"/{pmid}/" in reviewed for kind, pmid in linked)
    fixture = {
        "query": screen.QUERY,
        "fields": screen.DETAIL,
        "version": {},
        "studies": {
            "abc": {
                "hasResults": False,
                "protocolSection": {
                    "identificationModule": {"nctId": "abc"},
                    "designModule": {
                        "studyType": "INTERVENTIONAL",
                        "designInfo": {"allocation": "RANDOMIZED"},
                    },
                    "statusModule": {"overallStatus": "WITHDRAWN"},
                },
            }
        },
    }
    assert screen.screen(fixture)["records"] == 1
    fixture["studies"]["abc"]["protocolSection"]["referencesModule"] = {
        "references": [{"type": "BACKGROUND"}, {"type": "DERIVED", "pmid": "456"}]
    }
    rec = screen.screen(fixture)["randomized"]["abc"]
    assert rec["background_references"] == 1
    assert rec["other_references"] == [["DERIVED", "456"]]
    with pytest.raises(ValueError, match="empty"):
        screen.screen({**fixture, "studies": {}})
    with pytest.raises(ValueError, match="Mismatched"):
        screen.screen({**fixture, "studies": {"wrong": fixture["studies"]["abc"]}})
