"""Two USDA definite-delivery awards. Match cases by specification, route and deadline."""

import re
from collections import Counter
from typing import NamedTuple

from pypdf import PdfReader
from steel_balance_sources import number, pages, require
from trade_forecast_data import check

# Only 24/#300. No aggregation with the institutional 6/#10 packaging.
SMALL = {"100306", "100308", "100310", "100311", "100314", "100320", "100328", "100331"}
LARGE = {"100307", "100309", "100313", "100315", "100329"}


class Lot(NamedTuple):
    material: str
    period: str
    zip_code: str
    cases: int


def layout(path):
    return "\n".join(
        p.extract_text(extraction_mode="layout", layout_mode_space_vertically=False)
        for p in PdfReader(path).pages
    )


def amendment(path, key):
    form = PdfReader(path).get_fields()
    check(key in form["9A"]["/V"], "Wrong USDA amendment")
    return form["Description of Amendment/Modification"]["/V"]


def requested(text):
    """Vertical wraps separate quantities from item ids. Reconcile every section."""
    _, body = text.split("Bid invitation Item details")
    markers = list(re.finditer(r"(?m)^ *(\d+) +(1003\d\d) ", body))
    dates = re.findall(r"(\d\d/\d\d/2022-\d\d/\d\d/2022) +(\d{5})", body)
    amounts = [number(x) for x in re.findall(r"([\d,]+)\.00(?:0)?\b", body)]
    labels = re.findall("Total Quantity for +(.+?) +CS", body)
    check(len(dates) == len(markers) > 0 and labels[-1] == "Invitation", "Bad schedule")
    out = {}
    sections = iter(labels)
    i = 0
    for row, (period, z) in enumerate(dates):
        m = markers[row]
        code = m[2]
        end = markers[row + 1].start() if row + 1 < len(markers) else len(body)
        segment = body[m.start() : end].partition("Total Quantity for")[0]
        # Five-digit items in the invitation wrap the final zero. The
        # award file has unsplit ids. Join them exactly, including split truckloads.
        check(period in segment and segment.count("/2022-") == 1, "Unpaired delivery period")
        wrap = re.findall(r"(?m)^ *0(?: +|$)", segment)
        key = number(m[1]) * (10 if wrap else 1)
        check(len(wrap) <= 1 and key % 10 == 0 and key not in out and amounts[i] > 0, "Item number")
        out[key] = Lot(code, period, z, amounts[i])
        i += 1
        if row + 1 == len(markers) or markers[row + 1][2] != code:
            label = next(sections)
            check(
                code in SMALL | LARGE and label.endswith("24/300" if code in SMALL else "6/10"),
                "Wrong package",
            )
            check(
                sum(x.cases for x in out.values() if x.material == code) == amounts[i],
                "Wrong quantity by material",
            )
            i += 1
    check(
        i + 1 == len(amounts) == len(labels) + len(dates)
        and sum(x.cases for x in out.values()) == amounts[-1],
        "Total cases",
    )
    return out


def awards(text, orders):
    """Sum by invitation item, since a single item can span several award rows."""
    head, body = text.split("PURCHASE DETAILS")
    (total,) = re.findall(r"TOTAL +([\d,]+)\.000 *CS", head)
    reports = re.findall(r"([\d,]+) cases of (1003\d\d)", head)
    gaps = {k: number(x) for x, k in reports}
    check(len(gaps) == len(reports) > 0, "Duplicate or missing shortfall")
    won = Counter()
    seneca = Counter()
    lines = 0
    parts = re.split(r"Contractor Total +([\d,]+)\.000 *CS", body)
    check(len(parts) > 1 and not re.search(r"\.000 *CS", parts[-1]), "Contractor totals")
    for group, subtotal in zip(parts[:-1:2], parts[1::2], strict=True):
        rows = re.findall(r"(?m)^ *(\d+) +.*?([\d,]+\.000) *CS", group)
        check(rows and sum(number(q[:-4]) for _, q in rows) == number(subtotal), "Supplier total")
        for key, raw in rows:
            item = number(key)
            cases = number(raw[:-4])
            check(item in orders and cases > 0, "Unmatched award")
            won[item] += cases
            if "SENECA FOODS" in group:
                seneca[orders[item].material] += cases
        lines += len(rows)
    check(
        sum(won.values()) == number(total)
        and all(orders[key].cases == cases for key, cases in won.items()),
        "Overfill or partial item",
    )
    short = Counter()
    for key, row in orders.items():
        if key not in won:
            short[row.material] += row.cases
    check(dict(short) == gaps, "Printed shortfall does not reconcile")
    return (
        set(won),
        seneca,
        {
            "asked_items": len(orders),
            "award_lines": lines,
            "awarded_items": len(won),
            "awarded_cases": sum(won.values()),
            "contractors": len(parts) // 2,
        },
    )


def match(prior, later, successes):
    """Match like lots once. Drop ZIP only as a sensitivity. No assumed deliveries."""
    by_lot = Counter(prior)
    requests = Counter(later)
    filled = Counter(successes)
    check(filled <= requests, "New awards outside the invitation")
    strict = by_lot & requests

    def broad(lots):
        return Counter(row._replace(zip_code="") for row in lots.elements())

    check(broad(by_lot) == broad(requests), "Different request even ignoring ZIP")

    def volume(lots):
        return sum(row.cases * n for row, n in lots.items())

    old = volume(by_lot)
    exact = volume(by_lot & filled)
    possible = volume(filled)
    return {
        "exact_lots": strict.total(),
        "later_lots": requests.total(),
        "exact_cases": volume(strict),
        "later_cases": old,
        "covered_exact": exact,
        "covered_if_zip_can_change": possible,
        "uncovered_if_linked": [old - possible, old - exact],
        "uncovered_cans_if_linked": [24 * (old - possible), 24 * (old - exact)],
        "prior_short_cases_by_month": [
            sum(t.cases for t in by_lot.elements() if t.period.startswith(m))
            for m in ("10", "11", "12")
        ],
        "exact_recovery_by_month": [
            sum(t.cases for t in (by_lot & filled).elements() if t.period.startswith(m))
            for m in ("10", "11", "12")
        ],
    }


def coverage(folder):
    spec = pages(folder / "amsSpec2021.pdf")
    require(spec(8), "24/#300", "two 12/#300")
    require(spec(26), "24/300 cans", *sorted(SMALL))
    require(
        amendment(folder / "usda8498amend1.pdf", "2000008498"),
        "2021/2022 and packed in calendar year 2022",
    )
    require(
        amendment(folder / "usda8498amend2.pdf", "2000008498"),
        "Kosher certified facility",
        "100311- CORN WHOLE KERNEL",
        "100306- BEANS GREEN",
    )
    data = []
    for n, date in [(8498, "May 18, 2022"), (8589, "June 27, 2022")]:
        inv = layout(folder / f"usda{n}inv.pdf")
        pca = layout(folder / f"ams200000{n}.pdf")
        require(
            inv,
            "Invitation Type : Definite Delivery",
            f"200000{n}",
            "quantities listed are estimates and subject to adjustment",
        )
        require(pca, date, f"200000{n}", "October 1, 2022, and December 31, 2022")
        if n == 8589:
            require(
                inv,
                "2021/2022 and packed in calendar year 2022",
                "Kosher certified facility",
                "100311- CORN WHOLE KERNEL",
            )
        orders = requested(inv)
        data.append((orders, *awards(pca, orders)))
    (earlier, a, sen_first, c1), (later, b, sen_second, c2) = data
    check(
        {lot.material for lot in earlier.values()} == SMALL | LARGE
        and all(lot.material in SMALL for lot in later.values()),
        "Package coverage",
    )
    gaps = [row for k, row in earlier.items() if k not in a and row.material in SMALL]
    check(not (set(gaps) & {earlier[k] for k in a}), "Ambiguous earlier award")
    paired = match(gaps, later.values(), [later[k] for k in b])
    why = Counter()
    for raw, cause in re.findall(
        r"([\d,]+) cases of 1003\d\d[^\n]*?due to (vendor constraints|no offers)", pca
    ):
        why[cause] += number(raw)
    check(sum(why.values()) == paired["uncovered_if_linked"][0], "Missing explanation")

    def by_material(group):
        asked = sum(t.cases for t in earlier.values() if t.material in group)
        first = sum(earlier[k].cases for k in a if earlier[k].material in group)
        second = sum(later[k].cases for k in b if later[k].material in group)
        return [asked, first, second, asked - first - second]

    return {
        "may": c1,
        "june": c2,
        "matching": paired,
        "asked_may_awarded_may_awarded_june_remaining_with_zip_changes": {
            **{k: by_material({k}) for k in sorted(SMALL)},
            "all_24_300": by_material(SMALL),
            "all_6_10": by_material(LARGE),
        },
        "unawarded_in_june_by_reason": dict(why),
        "seneca_awarded_cases": [sum(sen_first.values()), sum(sen_second.values())],
        "seneca_second_by_material": dict(sen_second),
    }
