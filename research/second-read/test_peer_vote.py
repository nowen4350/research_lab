"""Check the equal-time comparison with invented reads and exhaustive draws."""

import json
from decimal import Decimal as D
from itertools import permutations
from random import Random

import pytest
from cxr_replay import Pair, independent_votes
from peer_vote import (
    FIELDS,
    SAVED,
    Case,
    Peer,
    afford,
    compare,
    flip,
    ranks,
    reread,
    resample,
    shares,
    tie_weight,
    total,
    vote,
)
from selection import First


def case(film, human, again, positive, peers, reader="r", ai=0.5, seconds=60):
    first = First(reader, film, False, D(str(human)), D(str(ai)))
    named = tuple(Peer(f"p{i}", s, m) for i, (s, m) in enumerate(peers))
    return Case(Pair(first, again, seconds, float(positive), positive), named)


def random_cases(n=30, seed=4):
    rng = Random(seed)
    return [
        case(
            i,
            round(rng.random(), 2),
            rng.random(),
            rng.random() < 0.4,
            [(rng.random(), rng.uniform(1, 5)) for _ in range(rng.randint(2, 6))],
            reader=f"r{i % 3}",
            ai=round(rng.random(), 2),
            seconds=rng.randint(30, 200),
        )
        for i in range(n)
    ]


@pytest.mark.parametrize("weighted", [False, True])
def test_vote_matches_every_ordered_pair_of_peers(weighted):
    rng = Random(8)
    for c in random_cases():
        weight = {p.reader: rng.expovariate(1) if weighted else 1.0 for p in c.peers}
        first, truth = c.pair.initial >= 0.5, c.pair.positive
        mass, flipped, expected = 0.0, 0.0, dict.fromkeys(FIELDS, 0.0)
        for a, b in permutations(c.peers, 2):
            w = weight[a.reader] * weight[b.reader]
            mass += w
            split = (a.score >= 0.5) != first
            last = b.score >= 0.5 if split else first
            flipped += w * (first != last)
            expected["reads"] += w * (1 + split)
            expected["minutes"] += w * (a.minutes + split * b.minutes)
            expected["corrections"] += w * (first != truth and last == truth)
            expected["reversals"] += w * (first == truth and last != truth)
            kind = "false_negative" if truth else "false_positive"
            expected[kind] += w * ((last != truth) - (first != truth))
        assert flip(c, weight=weight) == pytest.approx(flipped / mass)
        if not weighted:
            got = dict(zip(FIELDS, vote(c), strict=True))
            assert got == pytest.approx({k: v / mass for k, v in expected.items()})


def test_resampled_contrasts_surround_the_direct_totals():
    cases = random_cases(60)
    ones, zeros = [1.0] * 60, [0.0] * 60
    out = resample(cases, {"vote": (ones, zeros), "reread": (zeros, ones)}, 300)
    for name, action in (("vote", vote), ("reread", reread)):
        direct = total([action(c) for c in cases], ones)
        for j, field in enumerate(FIELDS[:2]):
            low, high = out[name][field]
            assert low < direct[j] < high


def test_vote_agrees_with_the_published_enumeration():
    cases = random_cases()
    pools = {(c.pair.first.film, False): tuple(p.score >= 0.5 for p in c.peers) for c in cases}
    old = independent_votes([c.pair for c in cases], pools)
    new = dict(zip(FIELDS, total([vote(c) for c in cases], [1.0] * len(cases)), strict=True))
    assert new["reads"] == pytest.approx(len(cases) + old["third_reads"])
    assert new["corrections"] == pytest.approx(old["corrections"])
    assert new["reversals"] == pytest.approx(old["reversals"])


def test_reread_moves_the_right_error():
    miss = case(1, 0.2, 0.8, True, [])
    alarm = case(2, 0.2, 0.8, False, [])
    assert reread(miss) == (-1, 0, 1, 0, 1, 1)
    assert reread(alarm) == (0, 1, 0, 1, 1, 1)


def test_queue_ignores_the_label_reread_and_peers():
    cases = random_cases()
    altered = [
        case(
            c.pair.first.film,
            c.pair.first.human,
            1 - c.pair.again,
            not c.pair.positive,
            [(1 - p.score, 9) for p in c.peers],
            reader=c.pair.first.reader,
            ai=c.pair.first.ai,
        )
        for c in cases
    ]
    for rule in ("uncertainty", "gap"):
        assert ranks(cases, rule) == ranks(altered, rule)
    assert ranks(cases, "gap") != ranks(cases, "uncertainty")


def test_both_actions_spend_the_same_budget():
    cases = random_cases()
    for rule in ("uncertainty", "gap", "uniform"):
        for unit, budget in (("minutes", 20), ("reads", 8)):
            out = compare(cases, budget, rule, unit=unit)
            assert out["reread"][unit] == pytest.approx(budget)
            assert out["vote"][unit] == pytest.approx(budget)
    costs = [1.0] * len(cases)
    assert sum(shares(cases, "gap", afford(cases, "gap", costs, 7.5))) == pytest.approx(7.5)
    assert afford(cases, "gap", costs, 1000) == 10


def test_tie_weight_needs_a_real_tradeoff():
    assert tie_weight({"false_negative": 2, "false_positive": -5}) == 2.5
    assert tie_weight({"false_negative": -2, "false_positive": -5}) is None


def test_saved_aggregates_reconcile():
    saved = json.loads(SAVED.read_text())
    base = saved["first"]["false_negative"] + saved["first"]["false_positive"]
    assert saved["first"]["reads"] == 1738
    for rows in saved["minutes_per_reader"].values():
        for row in rows.values():
            assert row["vote"]["minutes"] == pytest.approx(row["reread"]["minutes"], abs=1e-4)
            for action in ("vote", "reread"):
                r = row[action]
                assert r["false_negative"] + r["false_positive"] == pytest.approx(
                    base - r["corrections"] + r["reversals"], abs=1e-4
                )
    cells = {k: v for k, v in saved["same_films"].items() if k != "all_films"}
    assert sum(c["first"]["reads"] for c in cells.values()) == 1738
