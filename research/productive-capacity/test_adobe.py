"""Compare optimal quotes with every possible bid and check reported denominators."""

from itertools import product

import pytest
from adobe import DEMAND, LEDGER, RESULTS, amounts, offer, results

from data.evidence import read


def test_reported_years_and_plan():
    docs = read(LEDGER)["documents"]
    actual = results(docs)
    assert actual == read(RESULTS)
    old, new = actual["accounts_usd_millions"].values()
    assert old["subscriptions"] == 22904
    assert old["customer_groups"] == round(16303 + 6495, -1)
    assert new["subscriptions"] == 25871
    assert new["creativity_pct_of_total"] == round(100 * (18280 - 6390) / 26642, 1)
    assert old["subscription_gross_margin_pct"] == round(100 * (1 - 2027 / 22904), 2)
    assert new["subscription_gross_margin_pct"] == round(100 * (1 - 2440 / 25871), 2)
    assert actual["pro_annual_cents_billed_monthly"] == 12 * 6999


def test_missing_quarter_cannot_shift_annual_columns():
    docs = read(LEDGER)["documents"]
    row = next(d for d in docs["sheet.pdf"]["checks"] if d.get("key") == "creativity")
    row["text"] = row["text"].replace("2.98 ", "")
    with pytest.raises(ValueError, match="cells"):
        amounts(docs)


def test_optimization_against_all_bids():
    # Also exercise a single tier, buyer indifference, losing offers and shutdown.
    for v, w, cost, cap, ties in product(
        range(1, 6), range(1, 6), range(1, 6), range(1, 7), [0, 1]
    ):
        result = offer(((v, 2), (w, 1)), cap, cost, win_ties=bool(ties))
        profits = [0]
        for price in range(1, 8):
            sold = sum(price <= value for value in (v, v, w)) if price < cap + ties else 0
            profits.append(sold * (price - cost))
        assert result["contribution_cents"] == max(profits)
        assert result["revenue_cents"] - cost * result["adobe_ads"] == max(profits)
        assert result["market_ads"] == sum(
            min(result["price_cents"] or cap, cap) <= value for value in (v, v, w)
        )


def test_more_business_can_leave_less_after_runtime():
    old = offer(DEMAND, 30, 10)
    new = offer(DEMAND, 20, 10)
    assert old["adobe_ads"] == 5000 and new["adobe_ads"] == 8000
    assert old["revenue_cents"] < new["revenue_cents"]
    assert new["contribution_cents"] < offer(DEMAND, 20, 10, win_ties=True)["contribution_cents"]
    assert 8000 * (20 - 10) < old["contribution_cents"] < offer(DEMAND, 20, 7)["contribution_cents"]
    threshold = read(RESULTS)["cost_cents_to_match_initial"]
    assert 8000 * (19 - threshold) == old["contribution_cents"]
    parity = offer(DEMAND, 10, 10)
    assert parity["market_ads"] == 8000 and not parity["adobe_ads"]
    assert not offer(((30, 10**9),), 10, 10, win_ties=True)["contribution_cents"]


def test_strict_replacement_threshold_at_fixed_bid():
    saved = read(RESULTS)
    n = saved["first_ads_above_annual_bill_at_cheaper_price"]
    bill = saved["pro_annual_cents_billed_monthly"]
    assert (n - 1) * 9 == bill < n * 9
    assert bill - saved["old_cost_cents_for_equal_contribution"] == 8000 * 9
    for invalid in ((), ((20, -1),), ((1.5, 4),)):
        with pytest.raises(ValueError):
            offer(invalid, 20, 10)
