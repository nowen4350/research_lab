"""Compare an Adobe subscription with competing bids per accepted ad."""

import argparse
import os
import re
import sys
from importlib.util import find_spec
from pathlib import Path

from bottleneck_data import HERE, verify

from data.evidence import read

LEDGER = HERE / "adobe-files.json"
RESULTS = HERE / "adobe.json"
DEMAND = ((30, 5000), (20, 3000))  # Value in cents, number of distinct briefs per year.


def offer(demand, outside, cost, *, win_ties=False):
    """Choose one whole-cent price after seeing the cheapest equivalent outside offer."""
    if not demand or any(type(x) is not int or x <= 0 for x in (outside, cost)):
        raise ValueError("Need demand and positive whole-cent execution prices")
    if any(type(x) is not int or x <= 0 for pair in demand for x in pair):
        raise ValueError("Expected positive whole-cent values and integer counts")

    def volume(price):
        return sum(n for value, n in demand if value >= price)

    # Within each volume tier, the highest winning price maximizes contribution.
    ceiling = outside if win_ties else outside - 1
    bids = {min(value, ceiling) for value, _ in demand}
    contribution, price = max(
        (((p - cost) * volume(p), p) for p in bids if p > cost), default=(0, None)
    )
    sold = volume(price) if price is not None else 0
    return {
        "outside_cents": outside,
        "cost_cents": cost,
        "price_cents": price,
        "market_ads": volume(price if price is not None else outside),
        "adobe_ads": sold,
        "revenue_cents": sold * (price or 0),
        "contribution_cents": contribution,
    }


def amounts(documents):
    """Read the same rows checked against the archive. Report all revenues in USD millions."""
    rows = {}
    for document in documents.values():
        for check in document["checks"]:
            if "key" in check:
                key = check["key"]
                if key in rows:
                    raise ValueError(f"Repeated financial row {key}")
                rows[key] = check["text"]

    years = {"FY2025": {}, "FY2026": {}}
    for key in ("subscriptions", "total", "subscription_cost"):
        # The release has two quarters followed by two full years, newest first.
        _, _, current, prior = [int(x.replace(",", "")) for x in rows[key].split() if x != "$"]
        years["FY2025"][key], years["FY2026"][key] = prior, current
    for key in ("productivity", "creative_and_marketing", "creativity", "cxo", "customer_groups"):
        # The data sheet has three blocks of four quarters and one annual column in billions.
        cells = re.findall(r"\b(\d+)\.(\d{2})\b", rows[key])
        if len(cells) != 15:
            raise ValueError(f"Missing data sheet cells for {key}")
        for year, (whole, fraction) in zip(years.values(), cells[9::5], strict=True):
            year[key] = int(whole + fraction) * 10
    for year in years.values():
        if (
            year["creativity"] + year["cxo"] != year["creative_and_marketing"]
            or year["creative_and_marketing"] + year["productivity"] != year["customer_groups"]
            or not 0 < year["subscription_cost"] < year["subscriptions"]
            or not year["customer_groups"] < year["subscriptions"] < year["total"]
        ):
            raise ValueError("Recheck the two reporting bases and rounding")
        year["creativity_pct_of_total"] = round(100 * year["creativity"] / year["total"], 1)
        gross = year["subscriptions"] - year["subscription_cost"]
        year["subscription_gross_margin_pct"] = round(100 * gross / year["subscriptions"], 2)

    _, pro = re.findall(r"\$(\d+)\.(\d{2})/month", rows["plans"])
    return years, 12 * int("".join(pro))


def results(documents):
    years, annual = amounts(documents)
    initial = offer(DEMAND, 30, 10)
    cheaper = offer(DEMAND, 20, 10)
    unit = cheaper["price_cents"] - cheaper["cost_cents"]
    return {
        "buyer_tiers": [list(tier) for tier in DEMAND],
        "accounts_usd_millions": years,
        "pro_annual_cents_billed_monthly": annual,
        "scenarios": {
            "initial": initial,
            "cheaper_outside": cheaper,
            "adobe_wins_ties": offer(DEMAND, 20, 10, win_ties=True),
            "adobe_cost_falls": offer(DEMAND, 20, 7),
            "parity": offer(DEMAND, 10, 10),
        },
        "cost_cents_to_match_initial": (
            cheaper["price_cents"] - initial["contribution_cents"] / cheaper["adobe_ads"]
        ),
        "first_ads_above_annual_bill_at_cheaper_price": annual // unit + 1,
        "old_cost_cents_for_equal_contribution": annual - cheaper["contribution_cents"],
    }


def check(root=None):
    documents = read(LEDGER)["documents"]
    if len(documents) != 7 or any(not doc.get("checks") for doc in documents.values()):
        raise ValueError("Expected seven documents with passage checks")
    if root is not None:
        count = verify(root / "adobe-free/work", documents)
        print(f"Verified {len(documents)} archived files and {count} passages.")
    actual = results(documents)
    if actual != read(RESULTS):
        raise ValueError("Adobe results changed. Review inputs and recompute.")
    print(f"Matched 2 fiscal years, 1 plan and {len(actual['scenarios'])} scenarios.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="replay from Git")
    mode.add_argument("--root", type=Path, help="also check the private archive")
    args = parser.parse_args()
    if args.root is not None and find_spec("cryptography") is None:
        # The issuer's PDFs require pypdf's optional reader already cached by the lab.
        os.execvp(
            "uv",
            [
                "uv",
                "run",
                "--locked",
                "--offline",
                "--with",
                "cryptography==51.0.1",
                "python",
                *sys.argv,
            ],
        )
    check(args.root)
