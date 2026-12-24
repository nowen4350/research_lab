from itertools import product

import pytest
from policy import HERE, company, entry, read, reconcile, verify


def test_award_units():
    x = entry("agency: 848,131 for 8 dc fast charging ports at park")
    assert x["ports"] == 8 and x["fast"] == 8 and not x["symbol"]
    assert entry("a: $1 to for four total level 2 charging ports")["fast"] == 0
    assert company("It's Electric PA Incorporated") == company("it's electric pa, inc.")
    assert company("EVgo Services LLCP") == company("EVgo Services LLC")
    assert company("EV Fast, LLC") != company("EVgo Services LLC")
    with pytest.raises(ValueError):
        entry("a: $800 for 8 chargers")
    with pytest.raises(ValueError):
        entry("a: $800 for 8 dc fast charging ports and 4 level 2 charging ports")
    first = [dict(x, county="bucks")]
    second = [dict(x, county="bucks", amount=x["amount"] // 2) for _ in range(2)]
    assert reconcile(first, second)["differences"] == [
        dict(
            county="bucks",
            recipient="agency",
            before=8,
            after=16,
            same_amount=False,
            december_rows=2,
        )
    ]
    with pytest.raises(ValueError):
        reconcile(first, [dict(x, county="chester")])
    with pytest.raises(ValueError):
        reconcile(first * 2, second)


def test_public_policy():
    s = read(HERE / "policy.json")
    verify(s)
    s["ports"]["october_by_county"]["bucks"]["ports"] -= 1
    with pytest.raises(ValueError):
        verify(s)


def test_equilibria():
    # Enumerate both pure strategies for each type and each message.
    strategies = list(product(range(2), repeat=2))
    count = 0
    for old, weights in product(range(13), ((1, 2), (2, 1), (1, 1))):
        separating = pooling = 0
        for send, act in product(strategies, repeat=2):
            count += 1
            if any(
                4 * (act[1 - send[s]] - act[send[s]])
                > (1 - 2 * send[s]) * (2 - s) * max(0, 10 - old)
                for s in (0, 1)
            ):
                continue
            if any(
                weights[1 - act[m]] * (send[1 - act[m]] == m)
                > weights[act[m]] * (send[act[m]] == m)
                for m in (0, 1)
            ):
                continue
            if act[send[0]] != act[send[1]]:
                separating += 1
                assert act == send == (0, 1)
            elif send == (0, 0):
                pooling += 1
        assert (separating == 1) == (6 <= old <= 8)
        assert pooling > 0
    assert count == 624
