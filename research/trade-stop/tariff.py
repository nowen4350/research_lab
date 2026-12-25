"""Tariff-line detail and conditional links between Thai sales and US receipts."""

import json
from collections import Counter
from decimal import Decimal

import factories
import shipment_matching
from cooling import Shock, path
from disruption import EQUIPMENT
from tariff_rules import classify

CODES = ("8415103040", "8415103060", "8415103080", "8415106000", "8415109000")
SELF = CODES[:3]
PLACES = {"total": 0, "CN": 156, "TH": 764, "ID": 360}
PERIODS = [100 * (2024 + i // 12) + i % 12 + 1 for i in range(34)]


def read_lines(doc, period, codes=CODES):
    rows = doc["data"]
    if not 0 < len(rows) == doc["count"] < 500 or doc["error"]:
        raise ValueError("Missing or truncated tariff data")
    checks = {
        "typeCode": "C",
        "freqCode": "M",
        "period": period,
        "refPeriodId": 100 * period + 1,
        "reporterCode": 842,
        "flowCode": "M",
        "classificationCode": "H6",
        "customsCode": "-1",
        "motCode": -1,
        "mosCode": "-1",
        "partner2Code": -1,
        "qtyUnitCode": 5,
    }
    totals = Counter()
    for r in rows:
        code = r["cmdCode"]
        n = r["qty"]
        if any(r[k] != v for k, v in checks.items()) or code not in codes or r["partnerCode"] <= 0:
            raise ValueError("Different tariff scope")
        if n is None or n != int(n) or n < 0:
            raise ValueError("Not an item count")
        totals[code, r["partnerCode"]] += int(n)
    return totals


def pool(totals, codes=CODES):
    countries = Counter()
    for (code, partner), n in totals.items():
        if code in codes:
            countries[partner] += n
    return countries


def report(totals, codes):
    countries = pool(totals, codes)
    total = sum(countries.values())
    return {k: countries[p] if p else total for k, p in PLACES.items()}


def reconcile(totals, reference):
    summary = report(totals, CODES)
    if [summary[k] for k in ("total", "CN", "TH")] != reference:
        raise ValueError("Inconsistent with six digits")


def monthly(root, goods):
    ledger = {}
    counts = []
    split = []
    empty = 0
    for p in PERIODS:
        doc = json.loads((root / f"stat-{p}.json").read_bytes(), parse_float=Decimal)
        if doc["count"] == 500 and len(doc["data"]) == 500:
            split.append(p)
            pieces = [
                (
                    json.loads(
                        (root / f"part-{p}-{c[-4:]}.json").read_bytes(), parse_float=Decimal
                    ),
                    [c],
                )
                for c in CODES
            ]
        else:
            pieces = [(doc, CODES)]
        batch = Counter()
        for page, codes in pieces:
            batch.update(read_lines(page, p, codes))
            counts.append(page["count"])
            empty += sum(r["qty"] == 0 for r in page["data"])
        reconcile(batch, goods["monthly"][EQUIPMENT][str(p)])
        ledger[p] = batch
    return ledger, {
        "rows": sum(counts),
        "zero_lines": empty,
        "months": len(ledger),
        "max_rows": max(counts),
        "pages_used": len(counts),
        "split_months": split,
    }


def summarize(ledger):
    total = Counter()
    for v in ledger.values():
        total.update(v)
    return {
        k: report(total, c)
        for k, c in (
            ("all", CODES),
            ("self", SELF),
            ("other", CODES[3:]),
            *((code, [code]) for code in CODES),
        )
    }


def slice_months(ledger, codes):
    return [
        tuple(row[k] for k in ("total", "CN", "TH"))
        for ledger_row in ledger.values()
        for row in [report(ledger_row, codes)]
    ]


def retained(ledger):
    def compute(codes):
        monthly = slice_months(ledger, codes)
        return {
            name: path(monthly, s)
            for name, s in {
                "direct": Shock(),
                "outside_25": Shock(loss=25),
                "thai_25": Shock(thai=25),
                "both_minimum_overlap": Shock(thai=25, loss=25),
                "both_maximum_overlap": Shock(thai=25, loss=25, nested=True),
                "delay": Shock(extra=25, lag=2),
            }.items()
        }

    pooled = compute(CODES)
    separate = [compute([code]) for code in CODES]
    return {
        "self": {k: [v["orders"], v["missed"], v["served_pct"]] for k, v in compute(SELF).items()},
        "other": {
            k: [v["orders"], v["missed"], v["served_pct"]] for k, v in compute(CODES[3:]).items()
        },
        "delayed_minimum_stock_all": pooled["delay"]["required_opening"],
        "delayed_minimum_stock_separate": sum(v["delay"]["required_opening"] for v in separate),
        "delayed_minimum_stock_by_code": {
            code: v["delay"]["required_opening"] for code, v in zip(CODES, separate, strict=True)
        },
    }


def timing(data, ledger):
    def ix(y, m):
        return 12 * (y - 2024) + m - 1

    sales = {
        ix(y, m): n
        for (code, field, y, m), n in data.items()
        if code == "040" and field == "export"
    }
    result = {}
    for key, table in {
        "all": ledger,
        "2025": subset(ledger, 2025, 12),
        "2026": subset(ledger, 2026, 10),
    }.items():
        receipts = {ix(p // 100, p % 100): report(rows, SELF)["TH"] for p, rows in table.items()}
        if not set(range(min(receipts) - 6, max(receipts) + 1)) <= sales.keys():
            raise ValueError("Not enough leading months")
        result[key] = {
            f"{a}_{b}": shipment_matching.compare(sales, receipts, a, b)
            for a, b in ((0, 0), (1, 1), (2, 2), (1, 2), (1, 3), (0, 3), (0, 6))
        }
    return result


def seasons(data, ledger):
    """Same January-October horizon. Shift only the seller year for placebos."""
    cases = {}
    for y in range(2024, 2027):
        targets = {p % 100: report(row, SELF)["TH"] for p, row in subset(ledger, y, 10).items()}
        trials = {}
        for seller in range(2024, 2027):
            sales = {
                m: data["040", "export", seller - 1 if m <= 0 else seller, m + 12 if m <= 0 else m]
                for m in range(-1, 10)
            }
            feasible = shipment_matching.compare(sales, targets, 1, 2)
            caps = {}
            for q in [500, 750, 900, 919, 920, 1000]:
                adjusted = {m: n * q // 1000 for m, n in sales.items()}
                bound, offered, blocked = shipment_matching.assign(adjusted, targets, 1, 2)
                caps[str(q)] = {
                    "minimum_short": sum(targets.values()) - bound,
                    "months_short_set": sorted(blocked),
                    "sales_available": sum(adjusted[m] for m in offered),
                    "demand_in_set": sum(targets[m] for m in blocked),
                }
            trials[str(seller)] = {
                "maximum_pct": feasible["maximum_pct"],
                "min_permille": feasible["minimum_permille_cap_for_this_max"],
                "eligible": sum(sales.values()),
            }
            if y == seller:
                trials[str(seller)].update(
                    {
                        "window_sales_nov_sep": list(sales.values()),
                        "arrivals": list(targets.values()),
                        "limit": caps,
                    }
                )
        cases[str(y)] = trials
    return cases


def subset(ledger, y, end):
    return {p: r for p, r in ledger.items() if p // 100 == y and p % 100 <= end}


def run(root, goods):
    ledger, support = monthly(root, goods)
    periods = {
        f"{y}-{last}": summarize(subset(ledger, y, last))
        for y, last in ((2024, 12), (2025, 12), (2025, 10), (2026, 10))
    }
    annual = periods["2025-12"]["self"]["TH"] - periods["2024-12"]["self"]["TH"]
    last = periods["2026-10"]["self"]
    recent = last["TH"] - periods["2025-10"]["self"]["TH"]
    return {
        "decisions": classify(annual, recent, (last["TH"], last["total"] - last["CN"])),
        "coverage": support,
        "periods": periods,
        "monthly_self": {str(p): report(r, SELF) for p, r in ledger.items()},
        "shocks": {str(y): retained(subset(ledger, y, 10)) for y in (2025, 2026)},
        "shipment_bound": timing(factories.read(root), ledger),
        "seasonal": seasons(factories.read(root), ledger),
        "ten_month_classes_2026": {
            code: [list(v[:2]) for v in slice_months(subset(ledger, 2026, 10), [code])]
            for code in CODES
        },
    }
