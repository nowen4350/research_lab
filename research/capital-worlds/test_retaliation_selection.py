"""Independent small enumerations for sector weighting, ties and matched exchanges."""

import itertools
import random

import pytest
from retaliation_lists import ca_inventory, classify_orders
from retaliation_match import distance, majority, match
from retaliation_score import ranks, top


def position(i, chosen=True, v=1, ch="22"):
    return {
        "hs": str(i),
        "chapter": ch,
        "family": ch + "05",
        "kind": "made",
        "usd": v,
        "s": 0.5,
        "use": "1",
        "prior": 0,
        "scores": {"bill": v},
        "chosen": chosen,
    }


def test_legal_boundaries():
    rows = classify_orders({"12345601", "12345602", "12345701"}, {"12345601", "12345701"})
    assert not rows["123456"]["all"] and rows["123457"]["all"]
    with pytest.raises(ValueError):
        classify_orders({"12345601"}, {"12345602"})
    assert ca_inventory(["71 - 5\n 7101.11.12 01 7121.99.89.00 5011.10.00 "]) == {"71011112"}


def test_ties_and_conditioning():
    cases = 0
    for bits in itertools.product(range(3), repeat=5):
        rows = [position(i, i < 2, v + 1) for i, v in enumerate(bits)]
        result, _ = ranks(rows, ("bill",))
        wins = sum(0.5 if a == b else int(a > b) for a, b in itertools.product(bits[:2], bits[2:]))
        assert result["macro"]["bill"] == round(wins / 6, 7)
        ways = [
            s
            for s in itertools.combinations(range(5), 2)
            if sum(bits[j] for j in s) == sum(sorted(bits)[-2:])
        ]
        expected = sum(sum(j < 2 for j in s) for s in ways) / len(ways)
        assert top(rows, "bill") == pytest.approx(expected)
        cases += 1
    assert cases == 243


def test_equal_chapters_not_equal_pairs():
    rows = [position(0, True, 1)] + [position(i, False, 20) for i in range(1, 10)]
    rows.extend(
        [position(10, True, 8, "23"), position(11, False, 4, "23"), position(12, True, 1, "24")]
    )
    report, _ = ranks(rows, ("bill",))
    assert report["pooled"]["bill"] == 0.1 and report["macro"]["bill"] == 0.5
    assert report["selected"] == 3 and report["informative"] == 2
    assert report["pairs"] == 10


def test_no_mixing_reuse_or_hidden_scale():
    yes = position(1)
    no = position(2, False, 4)
    assert distance(yes, no) == 1 and distance(yes, no, True) is None
    assert distance(yes, {**no, "kind": "mine"}) is None
    assert distance(yes, {**no, "chapter": "36"}) is None
    assert distance(yes, {**no, "usd": 5}) is None
    assert distance(yes, {**no, "usd": 2, "prior": 1}, True) is None
    v = majority([(yes, no), (no, yes), (no, no)], "bill")
    assert v["concordance"] == 0.5 and v["flips"] == 0 and v["without_largest"] is None


def test_numeric_pair_selection_against_brute_force():
    # The public suite can run without the optional scientific stack.
    pytest.importorskip("scipy.optimize")
    rng = random.Random(81)
    for _ in range(150):
        rows = [
            {
                **position(i, i < 3, rng.choice([1, 2, 3, 5, 10, 25, 100])),
                "s": rng.random(),
                "prior": rng.randrange(2),
            }
            for i in range(6)
        ]
        for tight in (True, False):
            pairs, _ = match(rows, tight)
            alternatives = []
            for order in itertools.permutations(rows[3:]):
                costs = [distance(a, b, tight) for a, b in zip(rows[:3], order, strict=True)]
                valid = [c for c in costs if c is not None]
                alternatives.append((-len(valid), sum(valid)))
            n, total = min(alternatives)
            assert len(pairs) == -n
            assert sum(distance(a, b, tight) for a, b in pairs) == pytest.approx(total)
    with pytest.raises(ValueError, match="Repeated"):
        match([position(0), position(0, False)])
