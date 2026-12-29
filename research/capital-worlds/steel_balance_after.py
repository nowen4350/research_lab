"""Producer and importer survey after the Weirton closure. Short tons unless noted."""

import math
import re
from fractions import Fraction as F
from itertools import combinations, product

from steel_balance_sources import number, readings, require
from trade_forecast_data import check

GROUPS = ("Subject sources", "Nonsubject sources", "All import sources")
ORIGINS = ("China", "Taiwan", "Turkey")
BORDER_2025 = dict(China=147303, Taiwan=131890, Turkey=78703)
BORDER_OTHER_2025 = 1465349
HEADER = "Item 2023 2024 2025 2023–25 2023–24 2024–25"


def survey_flows(text, table):
    require(text, "Table " + table, "Quantity in short tons", "Source Measure 2023 2024 2025")
    kept = [readings(text, g + " Quantity", 3) for g in GROUPS]
    for s, n, i in zip(*kept, strict=True):
        check(s + n == i and min(s, n) > 0, "Source balance")
    return kept


def direction(text, section, name, expected, values=None):
    """Check an exact section header and row. The changes are not in date order."""
    cut = text.split("\n" + section + ":\n")
    check(len(cut) == 2, "Section " + section)
    block = re.split(r"(?m)^[^\n]+:[ \t]*$", cut[1], maxsplit=1)[0]
    rows = [line for line in block.splitlines() if line.startswith(name + "..")]
    check(len(rows) == 1, "Missing or ambiguous " + name)
    seq = re.split(r"\.{2,}", rows[0], maxsplit=1)[1].split()
    check(len(seq) == 6 and all(t[0] in "▲▼" for t in seq[3:]), "Missing direction")
    result = "".join("+" if t[0] == "▲" else "-" for t in seq[3:])
    check(result == expected, "Changed direction " + section + " " + name)
    if values is None:
        check(seq[:3] == ["***"] * 3, "New observation")
    else:
        check(list(map(number, seq[:3])) == values, "Summary versus detailed table")
        for (i, j), sign in zip(((2, 0), (1, 0), (2, 1)), result, strict=True):
            check((values[i] - values[j]) * (1 if sign == "+" else -1) > 0, "Wrong direction")
    return result


def arrows(doc, shipments):
    a, b = doc(203), doc(204)
    require(a, "Table C.1", HEADER, "Quantity=short tons")
    require(b, "Table C.1 Continued", HEADER, "represent an increase")
    bits = {"market": direction(a, "U.S. consumption quantity", "Amount", "+-+")}
    # Isolate the quantity-share block before the separate value-share block.
    first = a.split("\nU.S. consumption value:")[0]
    for name in (*ORIGINS, *GROUPS):
        sign = "--+" if name == "China" else "+++"
        bits[name + " share"] = direction(first, "Importers' share (fn1)", name, sign)
        bits[name + " shipments"] = direction(
            a,
            name,
            "Quantity",
            "+-+" if name == "China" else "+++",
            shipments[GROUPS.index(name)] if name in GROUPS else None,
        )
        bits[name + " inventory"] = direction(a, name, "Ending inventory quantity", "+++")
    for section, label, sign in (
        ("U.S. producers'", "Practical capacity quantity", "---"),
        ("U.S. producers'", "Production quantity", "---"),
        ("U.S. producers'", "Capacity utilization (fn1)", "+++"),
        ("U.S. shipments", "Quantity", "---"),
        ("Export shipments", "Quantity", "++-"),
        ("Export shipments", "Ending inventory quantity", "+-+"),
    ):
        bits[section + " " + label] = direction(b, section, label, sign)
    # Preserve the discrepancy in the share of *arrivals*. Neither alternative
    # overrides C.1 on shares of US *deliveries* used in the growth bound.
    require(
        doc(95),
        "Imports from each of the subject sources increased by both quantity and by share.",
        "Turkey recorded the most growth",
    )
    require(doc(98), "Table 4.3", "Source Measure 2023–25 2023–24 2024–25")
    for name in ORIGINS:
        expected = ["▼***", "▼***", "▲***"] if name == "China" else ["▲***"] * 3
        check(
            readings(doc(98), name + " ppt Δ Quantity", 3, str) == expected,
            "Revisit import share sensitivity",
        )
        check(
            readings(doc(98), name + " %Δ Quantity", 3, str) == ["▲***"] * 3,
            "Change in import sign",
        )
    border = doc(112).split("Table continued.")[0]
    require(border, "Table 4.9", "border of entry, 2025", "Quantity in short tons", "All borders")
    require(doc(112), "imports for consumption data series")
    for name, total in [*BORDER_2025.items(), (GROUPS[1], BORDER_OTHER_2025)]:
        check(readings(border, name, 5)[-1] == total, "Revisit border coverage sensitivity")
    require(
        doc(116),
        "U.S. shipments of imports from China decreased in 2024",
        "market share was *** percentage points lower",
        "importers reported holding a portion of imports in inventory",
        "shipments of imports from Turkey increased the most",
    )
    require(doc(30), "initially declining slightly", "before increasing")
    require(
        doc(32), "nonsubject countries were the largest source", "rising from *** percent in 2023"
    )
    require(doc(45), "U.S. shipments decreased by *** percent")
    return bits


def envelope(shipments):
    """Strict outer bounds from signs and rounded shipments, without imputing a redaction.

    M=market, U=US shipments by mills, I=US shipments by importers, M=U+I.
    M24<M23<M25, U23>U24>U25, so M25-M24<I25-I24. A decline in
    China's share over 2023-25 bounds the increase from China by its 2023
    level times market growth. Growth in the nonsubject share over 2024-25
    limits that rate even if the 2024 drop is arbitrarily small.
    """
    (s0, _, s2), (_, n1, n2), (i0, i1, i2) = shipments
    check(i0 + 1 < i1 and i1 + 1 < i2 and n2 > n1 + 1 and min(s0, n1) > 0, "Inapplicable ordering")
    # Each printed quantity has an independent half-ton allowance in these outer bounds.
    domestic_low = i1 - i0 - 1
    max_recovery = i2 - i1 + 1
    delta = i2 - i0
    ratio = F(2 * n2 + 1, 2 * n1 - 1)
    china = F(2 * s0 + 1, 2) * (ratio - 1)
    check(0 < china < delta - 1 and 2 * max_recovery < 2 * s2 - 1, "Review interpretation")
    return {
        "domestic_loss_2023_24_or_2023_25_open": [domestic_low, delta + 1],
        "domestic_loss_2024_25_below": max_recovery,
        "market_fall_2024_or_rebound_2025_below": max_recovery,
        "market_growth_2023_25_pct_below": math.ceil(1000000 * (ratio - 1)) / 10000,
        "china_2023_25_gain_below": math.ceil(china),
        "china_pct_of_import_delivery_gain_below": math.ceil(1000000 * china / (delta - 1)) / 10000,
        "other_origins_gain_above": math.floor(delta - 1 - china),
        "taiwan_turkey_gain_above": math.floor(s2 - s0 - 1 - china),
        "2025_minus_2023_with_2025_china_removed_open": [-s0 - 1, max_recovery],
        "2025_only_remove_three_vs_2023_loss_above": math.floor(F(2 * s2 - 1, 2) - max_recovery),
        "both_years_remove_three_2023_25_change_open": [s0 - s2 - 1, max_recovery - s2 + s0 + 1],
    }


def calendar_stress(surveys, annual, food):
    """Scale the actual delivery change by a stipulated calendar loss and demand path.

    Apply the prior scenario to both coatings using US shipments this time.
    Use conservative outer bounds for the 2023 market from the report's ranking.
    """
    i0, i1, i2 = surveys[GROUPS[-1]]["us_shipments"]
    n0 = surveys[GROUPS[1]]["us_shipments"][0]
    # Market in 2023 exceeds 2024, which contains at least that year's import shipments.
    # Domestic mill shipments were below nonsubject shipments in 2023.
    low, high = i1 - F(1, 2), i0 + n0 + 1
    check(low < high, "Market range")
    measured = {}
    for y, gain, months in [(2024, i1 - i0, 8), (2025, i2 - i0, 12)]:
        scale = F(food[y][1], food[2023][1]) - 1
        loss = F(annual * months, 12)
        net = gain - loss
        amounts = [low * scale, high * scale]
        critical = [gain - max(amounts) - 1, gain - min(amounts) + 1]
        measured[str(y)] = {
            "published_million_cans": food[y][1],
            "loss_for_same_flow_per_food_can": [math.floor(critical[0]), math.ceil(critical[1])],
            "if_only_uniform_weirton_loss": {
                "assumed_domestic_loss": int(loss),
                "vs_flat_2023": int(net),
                "vs_2023_per_food_can": [
                    math.floor(critical[0] - loss),
                    math.ceil(critical[1] - loss),
                ],
            },
        }
    return measured


def residuals(imports, shipments):
    """Unallocated difference, not an inventory estimate."""
    out = {}
    for m, u, g in zip(imports, shipments, GROUPS, strict=True):
        gaps = [x - y for x, y in zip(m, u, strict=True)]
        check(gaps[0] < -1 and min(gaps[1:]) > 1, "Inventory stress requires these signs")
        out[g] = {
            "inbound": m,
            "us_shipments": u,
            "unallocated": gaps,
            "prior_stock_if_closed_at_least": -gaps[0] - 1,
            "if_no_other_movements_three_year_build": sum(gaps),
        }
    return out


def overlaps(origin_counts, total):
    """Attainable limits with three origin sets, optionally requiring nested price answers."""
    buyers, lower, primary = total
    p, q, r = origin_counts
    check(
        p[0] + q[0] + r[0] >= buyers >= max(p[0], q[0], r[0]) and buyers <= 12, "Bad origin margins"
    )
    # Names are arbitrary. Fix China's members, enumerate only the other two sets.
    united = frozenset(range(buyers))

    def detail(sets, j):
        return product(
            *(
                map(frozenset, combinations(s, c[j]))
                for s, c in zip(sets, origin_counts, strict=True)
            )
        )

    def feasible(sets):
        for cheap in detail(sets, 1):
            if len(frozenset.union(*cheap)) != lower:
                continue
            if any(len(frozenset.union(*b)) == primary for b in detail(cheap, 2)):
                return True
        return False

    valid = set()
    for tw, tr in product(combinations(united, q[0]), combinations(united, r[0])):
        a, b, c = frozenset(range(p[0])), frozenset(tw), frozenset(tr)
        if a | b | c != united:
            continue
        stats = (len(a - (b | c)), len(a & b & c), len((a & b) | (a & c) | (b & c)))
        valid.add((stats, feasible((a, b, c))))
    result = {}
    for flag, k in [(False, "source_only"), (True, "nested_prices")]:
        cols = [t for t, f in valid if f or not flag]
        check(cols, "Infeasible survey")
        result[k] = {
            name: [min(col), max(col)]
            for name, col in zip(
                ("only_china", "all_three", "multiple"), zip(*cols, strict=True), strict=True
            )
        }
    return result


def buyers(doc, shipments):
    t = doc(139)
    require(
        t,
        "received responses from 12 purchasers",
        "6.4 million short tons",
        "Table 5.13",
        "includes all other sources and unknown sources",
    )
    keys = readings(t, "All firms", 6, str)
    domestic, subj, other = map(number, keys[:3])
    check(keys[3:] == ["(17.7)", "11.4", "6.3"], "Purchaser shares")
    require(doc(140), "Table 5.14", "8 reported", "availability, size ranges", "plenty of capacity")
    shifts = {c: readings(doc(140), c, 6) for c in ("United States", *ORIGINS)}
    check(all(sum(x) == 12 for x in shifts.values()), "Purchase counts")
    t = doc(142).split("Table 5.16")[-1]
    require(t, "by source", "Choice", "based on", "price Quantity")
    counts = []
    for g in (*ORIGINS, GROUPS[0]):
        x = readings(t, g, 4, str)
        check(x[-1] == "***", "Recheck disclosed diversion")
        counts.append(list(map(number, x[:3])))
    require(
        doc(71),
        "All three U.S. producers and 15 of 27 importers",
        "11 reported the constraints occurred during 2023, "
        "9 reported they occurred during 2024, 7 during 2025",
        "Weirton mill in 2024 impacted its own ability to meet its contractual obligations",
        "a fire at a mill in Turkey limited supply for about four months in 2025",
    )
    require(
        doc(74), "Table 2.6", "Qualified/ability to meet specifications 4 0 0 4", "Price 2 1 6 9"
    )
    producer, imp = doc(76).split("Table 2.8")
    require(producer, "Table 2.7", "Always Frequently Sometimes Never")
    require(imp, "Always Frequently Sometimes Never")
    tradeoff = {
        k: readings(imp, k, 4)
        for k in ("United States vs. China", "China vs. Taiwan", "United States vs. Other")
    }
    require(doc(73), "Table 2.5", "Domestic demand U.S. producers 0 0 2 0 0")
    demand = readings(doc(73), "Domestic demand Importers", 5)
    drop = sum(shifts["United States"][3:5])
    return {
        "purchases": domestic + subj + other,
        "subject": subj,
        "above_subject_us_deliveries": subj - sum(shipments[0]),
        "purchaser_share_moves_pp": keys[3:],
        "patterns": shifts,
        "instead_of_us_lower_price_primary": dict(zip((*ORIGINS, GROUPS[0]), counts, strict=True)),
        "domestic_down_and_import_instead": [
            max(0, drop + counts[-1][0] - 12),
            min(drop, counts[-1][0]),
        ],
        "overlap": overlaps(counts[:3], counts[-1]),
        "interchangeable_importers": tradeoff,
        "interchangeable_us_china_producers": readings(producer, "United States vs. China", 4),
        "domestic_demand_importer_counts": demand,
    }


def after(doc):
    require(doc(1), "Publication 5745", "June 2026", "(Preliminary)")
    require(doc(14), "three firms accounting for all known U.S. production", "27 U.S. importers")
    require(
        doc(25),
        "majority of domestically produced tin mill products were sold to can manufacturers",
    )
    require(doc(56), "chromium oxides", "whether or not coated with a plastic material")
    require(doc(83), "reduction of more than half", "zero capacity and zero production in 2025")
    require(
        doc(100),
        "U.S. producers’ distribution was limited to two categories",
        "other tinplate",
        "other TFS",
        "majority of D&I tinplate, laminated TFS, and other TFS",
    )
    require(
        doc(103),
        "China and Turkey also showed most shipments below 39 inches",
        "majority of total shipments in all width categories except those below 39 inches",
    )
    require(doc(187), "Table 7.15", "Inventories quantity All import sources *** *** ***")
    require(doc(37), "ending inventories during the POI", "would overstate the increase")
    imports = survey_flows(doc(96), "4.2")
    shipments = survey_flows(doc(117), "4.11")
    return {
        "changes_order_2023_25_2023_24_2024_25": arrows(doc, shipments),
        "surveys": residuals(imports, shipments),
        "bounds": envelope(shipments),
        "purchasers": buyers(doc, shipments),
    }
