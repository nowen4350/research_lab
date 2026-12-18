from itertools import product

import pytest
from comparison import compare, influential, minimum_reviews, summarize


def test_exact_extremes_with_shared_unknowns():
    # Try overlapping, disjoint, identical and nested lists. Count each unknown
    # once in every possible joint completion, even if both readers opened it.
    checked = 0
    for old, new in [([1, 2], [2, 3]), ([1, 2], [3, 4]), ([1, 2], [2, 1]), ([1, 2, 3], [2, 3])]:
        ids = sorted(set(old) | set(new))
        for grades in product([-1, 0, 1, 2], repeat=len(ids)):
            observed = dict(zip(ids, grades, strict=True))
            missing = [i for i in ids if observed[i] < 0]
            for threshold in (1, 2):
                deltas = {}
                for parts in product([0, 2], repeat=len(missing)):
                    given = observed | dict(zip(missing, parts, strict=True))
                    deltas[parts] = int(max(given[i] for i in new) >= threshold) - int(
                        max(given[i] for i in old) >= threshold
                    )
                got = compare([(old, new, observed)], threshold)
                assert got["possible_net"] == [min(deltas.values()), max(deltas.values())]
                assert got["net"] in deltas.values()
                active = set()
                for parts, delta in deltas.items():
                    for j, key in enumerate(missing):
                        flip = (*parts[:j], 2 - parts[j], *parts[j + 1 :])
                        if deltas[flip] != delta:
                            active.add(key)
                assert influential(old, new, observed, threshold) == active
                checked += 1
    assert checked == 800


def test_report_judged_slots_and_missing_outcomes():
    rows = [([10, 20], {10: 2}), ([11, 21], {11: 1, 21: -1}), ([12, 22], {12: 0, 22: 0})]
    assert summarize(rows) == {"hits": 1, "possible_hits": 2, "slots": 6, "judged_slots": 4}
    assert summarize(rows, 1)["hits"] == 2
    pairs = [([10], [20], {10: 2, 20: 0}), ([11], [21], {11: 1, 21: 2}), ([12], [12], {})]
    assert compare(pairs) == dict(wins=1, losses=1, ties=1, net=0, possible_net=[0, 0], same_set=1)
    with pytest.raises(ValueError, match="No cases"):
        compare([])
    with pytest.raises(ValueError, match="at least"):
        summarize([([], {})])


def test_cheapest_conclusive_reviews_against_all_partial_answers():
    # Use the same IDs across two cases. Assessments remain specific to a case.
    cases = [([1, 2], [2, 3], {}), ([1, 3], [3], {3: 0})]
    keys = [(j, p) for j, (a, b, g) in enumerate(cases) for p in sorted(set(a + b) - g.keys())]
    for known in product((-1, 0, 2), repeat=len(keys)):
        possible = []
        for state in product((-1, 0, 2), repeat=len(keys)):
            if any(k != -1 and k != s for k, s in zip(known, state, strict=True)):
                continue
            cost = known.count(-1) - state.count(-1)
            outcomes = set()
            for actual in product((0, 2), repeat=len(keys)):
                if any(s != -1 and a != s for a, s in zip(actual, state, strict=True)):
                    continue
                lookup = dict(zip(keys, actual, strict=True))
                net = 0
                for j, (old, new, g) in enumerate(cases):
                    net += any(lookup.get((j, p), g.get(p)) == 2 for p in new)
                    net -= any(lookup.get((j, p), g.get(p)) == 2 for p in old)
                outcomes.add(net > 0)
            if len(outcomes) == 1:
                possible.append((outcomes.pop(), cost))
        pairs = [
            (a, b, g | {p: v for (k, p), v in zip(keys, known, strict=True) if k == j})
            for j, (a, b, g) in enumerate(cases)
        ]
        assert minimum_reviews(pairs) == {
            "strict_lead": min((c for d, c in possible if d), default=None),
            "tie_or_behind": min((c for d, c in possible if not d), default=None),
        }
    with pytest.raises(ValueError, match="No cases"):
        minimum_reviews([])
    with pytest.raises(ValueError, match="first five"):
        minimum_reviews([(list(range(6)), [1], {})])
