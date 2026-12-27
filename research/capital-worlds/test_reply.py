"""Check against the original payoffs and posterior, including the unselected frontier."""

from fractions import Fraction as Q
from itertools import product

import pytest
from ai_trade import Account
from reply import cohorts, equilibrium, with_fixed_stakes


def optimal(p, gain):
    return p * gain >= max(0, gain)


def test_all_best_replies():
    checked = 0
    for q, c, loss, rent, fee in product(
        (Q(1, 4), Q(1, 2), Q(3, 4)), (Q(1, 3), Q(1, 2)), range(5), range(1, 4), range(3)
    ):
        sol = equilibrium(q, c, loss, rent, fee)
        grid = {Q(0), Q(1, 2), Q(1), sol.flexible_entry, 1 - c}
        # Include the exact candidate even when it lies between ordinary grid points.
        for x, r in product(grid, repeat=2):
            p = q * x / (1 - q + q * x)
            soft = optimal(x, (1 - r) * 1 - c)
            reply = optimal(r, p * loss - (1 - p) * rent - fee)
            assert (soft and reply) == (
                x == sol.flexible_entry and sol.min_reply <= r <= sol.max_reply
            )
        assert sol.starts == 1 - q + q * sol.flexible_entry
        assert sol.reversible_given_start * sol.starts == q * sol.flexible_entry
        for r in (sol.min_reply, sol.max_reply):
            assert sol.remains(r) == 1 - q + q * sol.flexible_entry * (1 - r)
        checked += 1
    assert checked == 270


def test_indifference_and_infeasible_reply():
    tied = equilibrium(Q(1, 2), Q(1, 3), 4, 2, fee=1)
    assert (tied.flexible_entry, tied.min_reply, tied.max_reply) == (1, 0, Q(2, 3))
    assert tied.remains(0) == 1 and tied.remains(Q(2, 3)) == Q(2, 3)
    assert equilibrium(Q(3, 4), Q(1, 2), 4, 2, fee=4).max_reply == 0
    with pytest.raises(ValueError):
        tied.remains(1)


def test_deterrence_without_frequent_restoration():
    base = equilibrium(Q(1, 2), Q(1, 2), 1, 3)
    new = equilibrium(Q(1, 2), Q(1, 2), 99, 1)
    assert base.starts == 1 and base.max_reply == 0
    assert new.starts == Q(50, 99) and new.reversible_given_start == Q(1, 100)
    assert new.max_reply == Q(1, 2)
    assert new.remains(new.max_reply) == Q(199, 396)


def test_change_the_initiators_fallback():
    for source, (us, china) in cohorts(180):
        with_backup, better = dict(cohorts(180, 30))[source]
        assert us.buyer == with_backup.buyer and us.seller == with_backup.seller
        assert china.seller == better.seller
        no = with_fixed_stakes(us, china)
        yes = with_fixed_stakes(with_backup, better)
        assert no.flexible_entry < 1 and no.max_reply == Q(1, 2)
        assert float(no.reversible_given_start) == pytest.approx(us.response_threshold())
        assert with_fixed_stakes(china, us).max_reply == 0
        if source == "imports":
            assert round(float(no.starts), 6) == 0.50073
            assert better.buyer < 250 < 500 < china.buyer
            assert yes.starts == 1 and yes.max_reply == 0
        else:
            assert source == "exports"
            assert round(float(no.starts), 6) == 0.509352
            assert better.buyer > 500
            assert no == yes
    for _, (us, china) in cohorts(1095, 30):
        assert us.buyer == china.buyer == 0
        assert with_fixed_stakes(us, china).max_reply == 0
        assert with_fixed_stakes(china, us).max_reply == 0


def test_no_silent_boundary_assumptions():
    respondent = Account(0, 5000, 200)
    for harm in (500, 299750, -1):
        with pytest.raises(ValueError):
            with_fixed_stakes(respondent, Account(0, harm, 1))
    for inputs in ((1, 0.5, 1, 1), (0.5, 1, 1, 1), (0.5, 0.5, 0, 0)):
        with pytest.raises(ValueError):
            equilibrium(*inputs)


def test_commitment_deterrence_and_loss():
    checked = 0
    for q, c, loss, rent, fee in product(
        (Q(1, 4), Q(1, 2), Q(3, 4)), (Q(1, 3), Q(1, 2)), range(1, 9), (1, 2), (0, 1)
    ):
        sol = equilibrium(q, c, loss, rent, fee)
        if sol.flexible_entry == 1:
            continue
        r = sol.max_reply
        discretionary = (1 - q) * (loss + r * (rent + fee)) + q * sol.flexible_entry * (
            (1 - r) * loss + r * fee
        )
        automatic = (1 - q) * (loss + rent + fee)
        assert discretionary == sol.starts * loss
        assert discretionary - automatic == (1 - q) * fee * (rent + fee) / (loss - fee)
        checked += 1
    assert checked > 0
