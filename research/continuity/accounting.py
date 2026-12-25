"""Track orders, accepted service, material content and commercial credit separately."""

import json
from datetime import date
from fractions import Fraction

import trade_mass
from pypdf import PdfReader

from data.evidence import html_text, normalized


def require(text, *pieces):
    for s in pieces:
        if s not in text:
            raise ValueError(f"Check units and transcription at {s!r}")


def percent(a, b):
    return round(100 * a / b, 4)


def possible_late(ordered, accepted, due):
    """Bounds on due units still unaccepted if we lack matching cohort IDs."""
    if not (0 <= accepted <= ordered and 0 <= due <= ordered):
        raise ValueError("Check the order and cutoff")
    return [max(due - accepted, 0), min(ordered - accepted, due)]


def award_windows(root):
    items = [json.loads((root / f"usorder{i}.json").read_bytes()) for i in (1, 3, 4, 0, 2)]
    base, *children = items
    parent = base["piid"]
    if parent != "SP800025D0007" or len({b["piid"] for b in children}) != 4:
        raise ValueError("Check vehicle and orders")
    summary = []
    for item in items:
        tx = item["latest_transaction_contract_data"]
        window = item["period_of_performance"]
        start, end = window["start_date"], window["end_date"]
        days = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
        if days <= 0 or tx["naics"] != "331492" or "ANTIMONY METAL" not in item["description"]:
            raise ValueError("Check procurement data")
        if item is not base and item["parent_award"]["piid"] != parent:
            raise ValueError("Unlinked order")
        summary.append(
            {
                "start": start,
                "end": end,
                "days_inclusive": days,
                "offers": tx["number_of_offers_received"],
                "product_code": tx["product_or_service_code"],
            }
        )
    if [s["start"] for s in summary] != sorted(s["start"] for s in summary):
        raise ValueError("Order dates changed")
    return {"vehicle": summary[0], "children": summary[1:]}


def orders(root):
    contract = normalized(html_text(root / "acdeal.html"))
    profile = normalized(html_text(root / "usac-k.html"))
    october = normalized(html_text(root / "ac3news.html"))
    projected = normalized(html_text(root / "decac.html"))
    quarterly = normalized(html_text(root / "ac3.html"))
    require(
        contract,
        "size standard: 850 employees",
        "year 1: 22 september 2025 to 21 september 2026",
        "year 1 743,425 year 2 1,420,106 year 3 1,356,357 year 4 1,619,337 year 5 1,546,645",
        "estimates only",
        "sb 99.65 min",
        "period not to exceed twenty-four (24) months",
    )
    require(
        profile,
        "100 full-time employees and 1 part-time employee",
        "primarily from one supplier in canada",
    )
    require(quarterly, "sole-source", "162,000 pounds of antimony metal ingots")
    require(
        october,
        "as of october 31, 2026",
        "total 3,030,091 $ 57.3 m 275,688",
        "through 2029",
        "0001 (sep 2025) 315,000 $ 9.9 m 275,688",
        "0002 (jan 2026) 60,513",
        "0003 (jun 2026) 654,578",
        "0004 (jun 2026) 2,000,000",
    )
    require(projected, "276,000 to 356,000 pounds", "gross product-weight basis", "847 metric tons")
    initial = [743425, 1420106, 1356357, 1619337, 1546645]
    issued = [315000, 60513, 654578, 2000000]
    accepted = 275688
    total = sum(issued)
    # Within the individual delivery orders the table reports acceptances only on 0001.
    return {
        "treasury": award_windows(root),
        "issued_lb": issued,
        "accepted_lb_by_order": [accepted, 0, 0, 0],
        "total_lb": total,
        "remaining_lb": total - accepted,
        "initial_estimate_lb": initial,
        "first_year_multiple": round(total / initial[0], 5),
        "share_first_pct": percent(accepted, issued[0]),
        "share_all_pct": percent(accepted, total),
        "first_order_unknown_due_lb": [0, issued[0] - accepted],
        "year_end_guidance_lb": [276000, 356000],
        "q3_approx_lb": 162000,
        "unknown_due_all_lb": [0, total - accepted],
        "if_only_total_acceptance_and_due_equals_first_lb": possible_late(
            total, accepted, issued[0]
        ),
    }


def project(root):
    doc = normalized(html_text(root / "perpt.html"))
    require(
        doc,
        "14,181 1.96 0.422 4.61 27.8 59,888 65.4",
        "104,625 1.43 0.064 1.91 149.9 67,443",
        "115.3 106.5 78.4 90.5",
        "payable antimony (%) 85%",
        "total recovered metals 4,223 1,156 106,484",
        "132,031 klbs",
        "total payable antimony mlbs 90.5",
    )
    ore = 14181000
    contained = 59888
    old, new, old_credit, new_credit = 115300, 106500, 78400, 90500
    return {
        "ore_t": ore,
        "contained_t": contained,
        "all_contained_t": 67443,
        "approx_grade_pct": percent(contained, ore),
        "ore_to_content": round(ore / contained, 3),
        "recovered_klb": [old, new],
        "payable_klb": [old_credit, new_credit],
        "recovered_change_pct": percent(new - old, old),
        "payable_change_pct": percent(new_credit - old_credit, old_credit),
        "payable_share_pct": [percent(old_credit, old), percent(new_credit, new)],
        "share_break_even_pct": percent(old_credit, new),
        "rounding_check_klb": round(106484 * 85 / 100, 2),
    }


def mineral(root):
    pdf = PdfReader(root / "mcs2026.pdf")
    text = normalized(pdf.pages[45].extract_text())
    require(
        text,
        "using imported feedstock",
        "12% of estimated domestic apparent consumption",
        "primary — 586 452 588 700",
        "secondary 4,050 4,100 3,490 3,330 3,500",
        "oxide 19,100 17,000 14,000 24,000 39,000",
        "27,800 24,500 20,700 28,600 45,000",
        "4,920 4,500",
        "2,690 2,900",
        "1,570 240",
        "85 81 81 86 91",
    )
    require(
        normalized(pdf.pages[46].extract_text()),
        "14 million tons of antimony",
        "substitutes as flame retardants",
    )
    panel = trade_mass.panel(root, "u", "282580")
    comparisons = {}
    for year, tons in enumerate([19100, 17000, 14000, 24000, 39000], 2021):
        us = trade_mass.weigh(panel[year])[0]
        mass = Fraction(us["kg"]) if us["ok"] else None
        if mass and mass.denominator != 1:
            raise ValueError("Non-integral kg, keep the precision")
        comparisons[str(year)] = {
            "mcs_oxide_content_t": tons,
            "comtrade_net_kg": int(mass) if mass else None,
            "implied_pct": percent(1000 * tons, int(mass)) if mass else None,
        }
    balances = {}
    for year, primary, secondary, apparent in [(2024, 588, 3330, 28600), (2025, 700, 3500, 45000)]:
        balances[str(year)] = {
            "primary_t": primary,
            "secondary_t": secondary,
            "apparent_t": apparent,
            "recycled_share_pct": percent(secondary, apparent),
        }
    net = 39000 + 4500 - 2900 - 240
    return {
        "imports": comparisons,
        "reported_t": balances,
        "net_2025_t": net,
        "reconstructed_apparent_t": net + 700 + 3500,
        "from_displayed_apparent_pct": percent(net, 45000),
        "from_components_pct": percent(net, net + 700 + 3500),
    }


def relative(planned, delivered):
    if len(planned) != len(delivered) or not planned or not sum(planned):
        raise ValueError("Check plan years")
    return {
        "plan": planned,
        "delivered": delivered,
        "sum_plan": sum(planned),
        "sum_delivered": sum(delivered),
        "below": sum(x < y for x, y in zip(delivered, planned, strict=True)),
        "relative_pct": percent(sum(delivered), sum(planned)),
    }


def programs(root):
    # Public manual transcriptions. The Navy PDF and GAO table are web-only.
    require(
        normalized(html_text(root / "rtxmirror.html")),
        "seven-year uca",
        "subject to congressional appropriations made on a fiscal year basis",
    )
    require(normalized(html_text(root / "rtx27.html")), "three times more tomahawks")
    require(
        normalized(PdfReader(root / "house.pdf").pages[115].extract_text()),
        "production remains near 1.1 boats per year",
    )
    require(
        normalized(html_text(root / "hii.html")),
        "one of only two companies",
        "four submarines of the first block",
        "six submarines of the second block",
        "eight submarines of the third block",
        "seven more submarines have been delivered through 2025",
    )
    require(normalized(html_text(root / "gd.html")), "14 virginia-class submarines in our backlog")
    # FY27 budget, WPN 2101 p.2. First entry from FY26 plus FMS, next from FY27.
    yr1 = [[55, 5, 258], [205, 39, 0]]
    yr2 = [[580, 138, 0]]
    new = [sum(map(sum, yr1)), sum(map(sum, yr2))]
    recert = [274 + 22 + 54, 350]
    combined = [x + y for x, y in zip(new, recert, strict=True)]
    return {
        "rounds": {
            "new_navy_army_fms": [yr1, yr2],
            "new": new,
            "recertified": recert,
            "total": combined,
            "navy_request": yr1[1][0] + yr2[0][0],
            "change_new_pct": percent(new[1] - new[0], new[0]),
            "change_all_pct": percent(combined[1] - combined[0], combined[0]),
        },
        "ships": {
            "years": [2019, 2020, 2021, 2022, 2023],
            "virginia": relative([3, 3, 2, 2, 1], [1, 1, 0, 2, 0]),
            "ddg51": relative([3, 4, 2, 3, 3], [1, 1, 1, 1, 3]),
            "through_2025": sum([4, 6, 8, 8]),
        },
    }


def build(root):
    return {
        **programs(root),
        "orders": orders(root),
        "project": project(root),
        "antimony": mineral(root),
    }
