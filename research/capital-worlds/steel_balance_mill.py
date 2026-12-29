"""Counterfactual replacement of one mill's historical sales. No estimated lost sales."""

import html
import math
import re
from fractions import Fraction as F
from itertools import accumulate, combinations

from steel_balance_history import CODES
from steel_balance_sources import number, pages, require
from steel_balance_trade import FREE, MONTHS, PLATE
from trade_forecast_data import check, month

KG_PER_ST = F("907.18474")


def scale(folder):
    annual = pages(folder / "cliffs23.pdf")
    quarter = pages(folder / "cliffs24q1.pdf")
    for glossary in (annual(5), quarter(3)):
        require(glossary, "Net ton (nt) 2,000 pounds")
    prior = annual(47)
    report = quarter(23)
    terms = "approximately 300,000 net tons per year"
    require(prior, "tin mill products at our Weirton", terms)
    require(
        report,
        "February 15, 2024",
        "idling of Weirton occurred in April 2024",
        "historically sold",
        terms,
    )
    require(
        pages(folder / "pub5507.pdf")(30),
        "second largest domestic supplier",
        "On April 20, 2024",
        "Weirton",
    )
    require(pages(folder / "pub5492.pdf")(103), "different coating lines")
    return number(terms.split()[1])


def wits(text, year, code, flow):
    """WITS annual H0 values are only a stress case. No reliable monthly split."""
    require(
        text,
        "HS Nomenclature used HS 1988/92 (H0)",
        f"HS Code {code}:",
        f"{flow}s is gross {flow.lower()}s",
    )
    matches = {}
    for raw in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.I | re.S):
        cells = [
            html.unescape(re.sub("<[^>]+>", "", s)).strip()
            for s in re.findall(r"<td\b[^>]*>(.*?)</td>", raw, re.I | re.S)
        ]
        if "World" not in cells and (flow == "Export" or cells[:1] != ["United States"]):
            continue
        check(
            len(cells) == 9
            and cells[:3] == ["United States", flow, code]
            and cells[4] == str(year)
            and cells[5] not in matches
            and cells[-1] == "Kg",
            "Wrong WITS series",
        )
        matches[cells[5]] = number(cells[-2])
    check(matches.get("World", 0) > 0, "Missing world cell")
    return matches


def world_exports(text, year, code):
    return wits(text, year, code, "Export")["World"]


def deltas(kg, start, ref, length, mode):
    """Repeat a fixed pre-idling year. In the exclusion stress the reference is intact."""
    check(mode in ("world", "other", "no_china"), "Unknown origin rule")
    check(
        ref + 12 <= start and month(start).month == month(ref).month,
        "Reference must be historical and aligned",
    )

    def flow(t, c, include):
        check(t in kg, "Missing month")
        return kg[t][c, 1] + (kg[t][c, 0] if include else 0)

    return [
        tuple(
            (flow(start + i, c, mode == "world") - flow(ref + i % 12, c, mode != "other"))
            / KG_PER_ST
            for c in (PLATE, FREE)
        )
        for i in range(length)
    ]


def mix_bounds(changes, loss):
    """Minimum opening over all constant chromium shares, then the worst mix.

    Separate stocks have to meet every cumulative deadline. Each is the maximum of
    lines in the share. Their sum reaches a minimum at an endpoint or a crossing
    and its maximum at an endpoint. No timing shifts across products.
    """
    check(changes and loss > 0, "Missing path")
    plate, free = zip(*changes, strict=True)
    lines = [[(0, 0)], [(0, 0)]]
    for i, (p, f) in enumerate(zip(accumulate(plate), accumulate(free), strict=True), 1):
        lines[0].append((-i * loss, i * loss - p))
        lines[1].append((i * loss, -f))

    def need(r):
        return sum(max(m * r + b for m, b in group) for group in lines)

    shares = {F(0), F(1)}
    for group in lines:
        for (m, b), (n, d) in combinations(group, 2):
            r = F(d - b, m - n)
            if 0 < r < 1:
                shares.add(r)
    return min(map(need, shares)), max(need(F(0)), need(F(1)))


def bridge(changes, loss):
    """Changes are gross entries in short tons. No assumed exports or other shocks."""
    margins = [sum(row) - loss for row in changes]
    stock = [0, *accumulate(margins)]
    trough = min(stock)
    check(len(changes) >= 12, "No full year")
    # Latest possible timing at each annual deadline. Assume zero lost
    # shipments until month twelve, then the entire year at once.
    deferred = [x + loss * (i % 12) for i, x in enumerate(stock)]
    return {
        "gross_gain": round(sum(map(sum, changes))),
        "opening_if_loss_only_at_each_year_end": round(-min(deferred))
        if len(changes) % 12 == 0
        else None,
        "last_negative_month_number": max((i for i, v in enumerate(stock) if v < 0), default=None),
        "ending_margin": round(stock[-1]),
        "opening_pooled": round(-trough),
        "first_trough_month_number": stock.index(trough) if trough < 0 else None,
        "short_if_no_carry": round(-sum(x for x in margins if x < 0)),
    }


def closure(folder, kg):
    annual = scale(folder)
    loss = F(annual, 12)
    start = next(i for i in MONTHS if month(i).isoformat() == "2024-05-01")
    check(MONTHS.stop - start == 30, "Revisit post-closure horizon")
    exports = {
        y: sum(
            world_exports((folder / f"wits{y}{code}.html").read_text(), y, code) for code in CODES
        )
        for y in (2023, 2024, 2025)
    }
    main = {}
    alternatives = {}
    for mode in ("world", "other", "no_china"):
        paths = {
            month(ref).year: deltas(kg, start, ref, 30, mode)
            for ref in range(start - 60, start, 12)
        }
        path = paths[2023]
        gain = sum(map(sum, path[:12]))
        plate, free = map(sum, zip(*path[:12], strict=True))
        lo, hi = max(0, 1 - plate / annual), min(1, free / annual)
        bounds = {
            "year_one_export_overlap_stress": [
                math.floor(gain - (exports[2024] + exports[2025]) / KG_PER_ST),
                math.ceil(gain + (exports[2023] + exports[2024]) / KG_PER_ST),
            ],
            "year_one_gains_by_coating": {PLATE: round(plate), FREE: round(free)},
            "year_one_chromium_pct_ending_nonnegative": None
            if lo > hi
            else [float(round(F(100) * r, 4)) for r in (lo, hi)],
        }
        for h in (12, 30):
            measures = bridge(path[:h], loss)
            measures["opening_separate_extremes"] = [round(x) for x in mix_bounds(path[:h], loss)]
            bounds[f"months_{h}"] = measures
        main[mode] = bounds
        # All complete May-April reference years in the original monthly panel.
        alternatives[mode] = {}
        for h in (12, 30):
            comparisons = [bridge(p[:h], loss) for p in paths.values()]
            gains = [row["gross_gain"] for row in comparisons]
            stocks = [row["opening_pooled"] for row in comparisons]
            alternatives[mode][str(h)] = {
                "gain_range": [min(gains), max(gains)],
                "pooled_opening_range": [min(stocks), max(stocks)],
                "end_covered": sum(sum(map(sum, p[:h])) >= loss * h for p in paths.values()),
                "any_initial_need": sum(
                    min(accumulate(sum(v) - loss for v in p[:h])) < 0 for p in paths.values()
                ),
            }
    return {
        "approximate_historical_annual_sales": annual,
        "wits_gross_exports_kg": exports,
        "may_2023_reference": main,
        "all_five_references": alternatives,
    }
