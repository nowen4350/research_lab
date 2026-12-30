import json
from itertools import product

import pytest
import sealed
from sealed_market import direct, enumerate_book, exhaustive, verify, workloads


def test_all_small():
    books = exhaustive()
    assert len(books) == 5461
    for b in books:
        verify(b, direct(b), brute=True)


def test_every_position_has_weakly_dominant_truthful_report():
    seen = 0
    for n in range(1, 6):
        for b in product(range(4), repeat=n):
            for i, v in enumerate(b):

                def payoff(x, v=v):
                    return v - x + 1 if x else 0

                truth = payoff(direct(b)[i])
                assert truth >= 0
                for r in range(4):
                    assert truth >= payoff(direct(b[:i] + (r,) + b[i + 1 :])[i])
                    seen += 1
    assert seen == 25488


def test_losing_bid_moves_every_invoice():
    for k in range(1, 65):
        for z in range(10):
            assert direct([10] * (2 * k - 1) + [z]) == [z + 1, 0] * k
    for z in (1, 9):
        e = sealed.example(z)
        assert (e["feasible"], e["masks"], e["sales"]) == (21, [21], 3 * z)
        assert e["removed"][::2] == [20 + z] * 3
        assert e["added_conflict"] == 20 + z


def test_nonlocal_conflict_and_bad_results():
    assert enumerate_book([10, 10, 10], [(0, 2)])[2] == 10
    for out in [[8], [7, 7], [0, 0], [1, 0], [False, 11]]:
        with pytest.raises(ValueError):
            verify([10, 10], out, brute=True)
    assert verify([10, 10], [11, 0]) == verify([10, 10], [0, 11]) == 10
    # A free winner and a loser must still be distinct.
    assert verify([9], [1]) == 9


def test_published_example_has_two_options_per_buyer():
    assert sealed.teaching_auction() == dict(
        total=250, accepted=[0, 100, 150], without=[250, 230, 200], paid=[0, 80, 100]
    )


def test_warm_lp_tie_check():
    b = workloads()[32][5]
    _, opts, welfare, without = enumerate_book([5, 8, 3])
    assert welfare == 8 and set(opts) == {2, 5}
    assert without == [8, 8, 8]
    assert verify([5, 8, 3], [6, 0, 4]) == verify([5, 8, 3], [0, 9, 0]) == 8
    assert verify(b, direct(b)) == 91


def test_receipt_fails_closed():
    d = json.loads(sealed.RESULT.read_text())
    sealed.check(d)
    d["results"]["128"]["raw"]["lean"]["ns"].pop()
    with pytest.raises(ValueError):
        sealed.check(d)
