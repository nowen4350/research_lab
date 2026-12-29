"""Offer limits, scheduled purchases and package controls in two USDA master rounds."""

import re
import warnings
from collections import Counter
from fractions import Fraction

import xlrd
from openpyxl import load_workbook
from pypdf import PdfReader
from steel_balance_sources import compact, number, pages, require
from steel_balance_tenders import SMALL, amendment
from trade_forecast_data import check

MIX = "100320"
CORN = "100311"
VEG = {
    "VEG MIX": MIX,
    "TOMATO": "100328",
    "PEAS": "100314",
    "CORN WHOLE": CORN,
    "POTATOES": "100331",
    "BEANS": "100306",
    "CORN CREAM": "100310",
    "CORN FRZ": "111053",
}
SENECA = "SENECA FOODS CORP"


def master(folder, n):
    """The material codes and quantities are in separate columns on some pages."""
    inv = PdfReader(folder / f"usda{n}inv.pdf")
    doc = compact(" ".join(p.extract_text() for p in inv.pages))
    text = doc.split("Bid invitation Item details")[1]
    sid = "2" + str(n).zfill(9)
    require(
        doc, sid, "IDIQ", "quantities listed are estimates", "subject to adjustment", "18 months"
    )
    descriptions = re.findall(r"\b(1\d{5}) ([A-Z][A-Z\d# (./)-]*?(?:CAN|CTN)-[^ ]*(?: LB)?)", text)
    values = list(map(number, re.findall(r"\b([\d,]+)\.00(?:0)?(?!\d)", text)))
    q = values[:-1:2]
    check(values[1:-1:2] == q and sum(q) == values[-1], "Invitation totals")
    labels = dict(descriptions)
    check(len(labels) == len(set(labels.values())) == len(q), "Missing or duplicate label")
    purchase = pages(folder / f"ams{sid}.pdf")
    total = compact(purchase(1))
    if n == 10164:
        total += " " + compact(purchase(2))
        require(total, "July 26, 2024", "January 1, 2025 and September 30, 2025")
        require(doc, "2024 onwards", "100311- CORN WHOLE KERNEL", "Minimum 2%")
    else:
        require(total, "June 24, 2021", "January 1, 2022, and June 30, 2022")
        change = amendment(folder / f"usda{n}amend1.pdf", sid)
        require(change, "June 2, 2021" if n == 7796 else "Pack Year requirement")
    head = total.split("PURCHASE DETAILS")[0]
    require(head, sid, "Minimum Maximum UOM")
    # Use only the physical maximum column. The minimum column is denominated in dollars.
    notes, summary = head.split("PURCHASE SUMMARY")
    material, footer = summary.split(" TOTAL ")
    reported = [number(v) for v in re.findall(r"([\d,]+)\.000\b", material)]
    names = sorted((s for s in labels.values() if s in material), key=material.index)
    rev = {s: k for k, s in labels.items()}
    maxima = {rev[s]: v for s, v in zip(names, reported, strict=True)}
    (v,) = re.findall(r"([\d,]+)\.000 CS", footer)
    check(sum(maxima.values()) == number(v), "Award maxima")
    return labels, dict(zip(labels, q, strict=True)), Counter(maxima), notes


def allocations(text):
    """Read three parallel columns in order. A blank set of bids is meaningful."""
    codes = [VEG[k] for k in re.findall("|".join(VEG), text)]
    regex = r"CS ([\d,]+)\.000\b"
    volume = list(map(number, re.findall(regex, text)))
    # Vendor delimits each offer block. Prices identify filled slots only.
    blocks = re.split(r"\bVendor\b", re.sub(regex, "", text))[1:]
    check(len(blocks) == text.count("VEGETABLE,") > 0, "Missing USDA block")
    for m, requested, block in zip(codes, volume, blocks, strict=True):
        bids = len(re.findall(r"\$\d+\.\d{4}\b", block))
        awarded = list(map(number, re.findall(r"(?<![.\d])([\d,]+)\.000\b", block)))
        check(
            block.count("Awarded") == 1
            and bids == len(awarded)
            and sum(awarded) <= requested
            and requested > 0,
            "Bid or award field",
        )
        yield m, requested, awarded, block


def pdf_round(folder, asks, maxima, notes):
    doc = pages(folder / "usda7796award.pdf")
    require(doc(1), "2000007796", "[2] Full Truckload", "Archive Date: 2021-12-03")
    require(doc(394), "Bid Array", "6/22/2021")
    require(
        doc(395), "Capacity Utilization", "Max Quantity", "Awarded Quantity", "Percent Utilized"
    )
    text = compact(" ".join(doc(i) for i in range(1, 395)))
    rows = Counter()
    offers = Counter()
    amounts = Counter()
    won = Counter()
    zero = Counter()
    partial = Counter()
    corn_seneca = 0
    for m, q, awarded, block in allocations(text):
        rows[m] += 1
        offers[m] += len(awarded)
        amounts[m] += q
        allotted = sum(awarded)
        won[m] += allotted
        if not awarded:
            zero[m] += q
        if 0 < allotted < q:
            partial[q - allotted] += 1
        if m == CORN and allotted:
            check(
                len(awarded) == 2
                and block.count("SENECA FOODS CORPORATION")
                == block.count("S.E.W. FRIEL, LLC")
                == 1,
                "Corn allocation ambiguous",
            )
            second = block.index("SENECA FOODS CORPORATION") > block.index("S.E.W. FRIEL, LLC")
            corn_seneca += awarded[int(second)]
    check(amounts == asks and set(rows) == set(VEG.values()), "Bid and contract quantities")
    gaps = {k: number(v) for v, k in re.findall(r"([\d,]+) cases of (1003\d\d)", notes)}
    check(dict(amounts - won) == gaps and amounts >= maxima, "Printed gaps or overfill")
    diff = {k: maxima[k] - won[k] for k in rows if maxima[k] != won[k]}
    check(
        set(diff) == {CORN} and sum(q * n for q, n in partial.items()) == diff[CORN],
        "Check partials",
    )
    # Seasonal limits only. Adding the separate joint half-month limits would double count.
    ceilings = []
    for i, who, code in [
        (402, "FRIEL", "100310"),
        (402, "FRIEL", CORN),
        (403, "SENECA", MIX),
        (404, "SENECA", CORN),
    ]:
        t = compact(doc(i))
        (pair,) = re.findall(
            who + r".{0,180}?" + code + r".{1,126}?TRK (\d+) (\d+)\.000 100\.00%", t
        )
        check(pair[0] == pair[1], "Seasonal trucks")
        ceilings.append(number(pair[0]))
    rates = [
        Fraction(q, n)
        for q, n in zip(
            [won["100310"], won[CORN] - corn_seneca, won[MIX], corn_seneca], ceilings, strict=True
        )
    ]
    check(rates == [1620, 1530, 1620, 1530], "Award and truck totals")
    return won, {
        "bid_lines": rows.total(),
        "offers": offers.total(),
        "cases_with_no_bid": dict(zero),
        "partial_lines": partial.total(),
        "summary_minus_array": diff,
        "corn_seneca_cases": corn_seneca,
        "filled_truck_limits_friel_cream_whole_seneca_mix_whole": ceilings,
        "implied_cases_per_truck_in_same_order": list(map(int, rates)),
        "lines_and_offers": {k: [rows[k], offers[k]] for k in rows},
    }


def weight_limits(cases, caps):
    """Crosswalk by independent physical quantities for the same vendor, SKU and period."""
    check(
        cases.keys() == caps.keys() and len(cases) > 1 and all(q > 0 for q in cases.values()),
        "Unmatched vendor",
    )
    rates = {Fraction(caps[k][1], q) for k, q in cases.items()}
    check(len(rates) == 1, "Inconsistent physical units")
    (rate,) = rates
    check(rate > 0 and all(a >= b >= 0 for a, b in caps.values()), "Bad capacity")
    extra = sum(a - b for a, b in caps.values()) / rate
    check(int(extra) == extra, "Nonintegral slack")
    return float(rate), int(extra)


def capacity(sheet, cases, ask):
    labels = sheet.row_values(0)
    check(
        labels[5:]
        == [
            "Delivery Period(s)",
            "Unit of Measure",
            "Max Quantity",
            "Awarded Quantity",
            "Percent Utilized",
        ],
        "Capacity header",
    )
    caps = {}
    seen = {}
    used = full = 0
    for i in range(1, sheet.nrows):
        n, v, plant, code, desc, span, unit, limit, won, share = sheet.row_values(i)
        if MIX not in code and "VEG MIX CAN" not in desc:
            continue
        check(
            (n, code, desc, unit) == ("2000010164", MIX, "VEG MIX CAN-24/300", "LB")
            and int(limit) == limit > 0
            and int(won) == won >= 0
            and won <= limit
            and abs(100 * won / limit - share) < 1e-6,
            "Wrong line or pounds",
        )
        key = (v, plant)
        periods = set(span.splitlines())
        known = seen.setdefault(key, set())
        check(periods and not periods & known, "Overlapping limits")
        known.update(periods)
        a, b = caps.get(key, (0, 0))
        caps[key] = (a + int(limit), b + int(won))
        used += 1
        full += won == limit
    (windows,) = {tuple(sorted(t)) for t in seen.values()}
    check(
        len(windows) == 18
        and windows[0].startswith("2025-01-01")
        and windows[-1].endswith("2025-09-30"),
        "Coverage of shipping periods",
    )
    rate, spare = weight_limits(cases, caps)
    gap = ask - sum(cases.values())
    return {
        "vendor_plants": len(seen),
        "periods": len(windows),
        "limits": used,
        "at_limit": full,
        "awarded_lb": sum(c[1] for c in caps.values()),
        "max_lb": sum(c[0] for c in caps.values()),
        "implied_lb_per_case": rate,
        "extra_cases_if_flexible": spare,
        "gap_fixed_to_flexible": [gap, max(gap - spare, 0)],
    }


def workbook(folder, labels, asks, maxima, notes):
    require(notes, "42,120 cs / 26 truckloads", "not awarded due to vendor capacity constraints")
    book = xlrd.open_workbook(folder / "usda10164award.xls")
    table, limits = book.sheets()
    check([table.name, limits.name.strip()] == ["Bid Array", "Capacity Utilization"], "Bid sheets")
    check(
        table.row_values(1)[5:]
        == ["Unit of Measure (UoM)", "Quantity (Order UOM)"]
        + ["Vendor Name", "Plant Name", "Offer Price", "Quantity Awarded"] * 10,
        "Bid slots",
    )
    amounts, won, by_supplier, sen = Counter(), Counter(), Counter(), Counter()
    counts, offers = Counter(), Counter()
    keys = {s: k for k, s in labels.items()}
    absent = partial = 0
    for i in range(2, table.nrows):
        row = table.row_values(i)
        m = keys[row[2]]
        check(row[0] == str(i - 1) and row[5] == "CS" and int(row[6]) == row[6] > 0, "Case line")
        target = int(row[6])
        amounts[m] += target
        counts[m] += 1
        sellers = set()
        qty = 0
        for j in range(7, len(row), 4):
            vendor, plant, quote, amount = row[j : j + 4]
            if not vendor:
                check((plant, quote, amount) == ("", "", ""), "Award without seller")
                continue
            check(plant and quote > 0 and int(amount) == amount >= 0, "Bad offer fields")
            sellers.add(vendor)
            offers[m] += 1
            qty += int(amount)
            if m == MIX:
                by_supplier[vendor, plant] += int(amount)
            if vendor == SENECA:
                sen[m] += int(amount)
        check(0 <= qty <= target, "Item exceeds ask")
        won[m] += qty
        if m == MIX:
            check(len(sellers) == 3, "Missing seller")
            absent += qty == 0
            partial += 0 < qty < target
    check(amounts == asks and dict(amounts - won) == {MIX: 42120}, "Unreconciled award")
    diff = {k: maxima[k] - won[k] for k in won if maxima[k] != won[k]}
    check(diff == {"100351": 330}, "Review discrepancy outside canned products")
    return won, {
        "bid_lines": counts.total(),
        "offers": offers.total(),
        "lines_and_offers": {k: [counts[k], offers[k]] for k in VEG.values()},
        "summary_minus_array": diff,
        "mixed_unfilled_lines": absent,
        "mixed_partial_lines": partial,
        "seneca_mix_cases": sen[MIX],
        "mixed_capacity": capacity(limits, by_supplier, asks[MIX]),
    }


def measured(rows, labels):
    header = next(rows)
    check(
        header[:2] == ("Vendor #", "Vendor Name")
        and header[4:6] == ("Material #", "Material Description")
        and "Quantity" in header[6],
        "AMS purchase header",
    )
    total = Counter()
    canner = Counter()
    seen = set()
    for vendor, name, _, group, k, desc, q, _price in rows:
        code = str(k)
        if code not in labels:
            continue
        check(
            labels[code] == desc
            and group == ("VEGETABLE, FROZEN" if code == "111053" else "VEGETABLE, CANNED")
            and (vendor, code) not in seen
            and int(q) == q > 0,
            "AMS purchase line",
        )
        total[code] += int(q)
        seen.add((vendor, code))
        if str(name).startswith(SENECA):
            canner[code] += int(q)
    check(total.keys() == labels.keys(), "Coverage of federal purchases")
    return total, canner, len(seen)


def purchases(folder, labels):
    """Verify each mixed-unit workbook subtotal in the corresponding pounds table."""
    results = {}
    buyer = [CORN, "100314", MIX]
    for fy in range(22, 27):
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="Cannot parse header or footer", category=UserWarning
            )
            book = load_workbook(folder / f"amsfy{fy}.xlsx", read_only=True, data_only=True)
            try:
                check(f"FY{fy}" in book.active.title, "Different report")
                total, canner, n = measured(iter(book.active.values), labels)
            finally:
                book.close()
        pdf = PdfReader(folder / f"amscomm{fy}.pdf")
        text = "\n".join(p.extract_text() for p in pdf.pages)
        require(text, "Pounds Dollars")
        for code, name in labels.items():
            (q,) = re.findall("^" + re.escape(name) + r" +([\d,]+) ", text, re.M)
            check(number(q) == total[code], "Incompatible units or fiscal totals")
        results[str(2000 + fy)] = {
            "selected_vendor_items": n,
            "matched_24_300_lb": sum(total[k] for k in SMALL),
            "whole_corn_peas_mix_lb": [total[k] for k in buyer],
            "seneca_listed_lb_same_order": [canner.get(k) for k in buyer],
            "frozen_corn_lb": total["111053"],
        }
    return results


def controls(folder):
    labels, a, ma, sa = master(folder, 7796)
    labels2, b, mb, sb = master(folder, 10164)
    check(labels.items() <= labels2.items() and labels.keys() == set(VEG.values()), "Product drift")
    w1, early = pdf_round(folder, a, ma, sa)
    w2, late = workbook(folder, labels2, b, mb, sb)
    codes = a.keys() & SMALL

    def compare(keys):
        return [sum(v[k] for k in keys) for v in (a, w1, b, w2)]

    _, other, got, notes = master(folder, 7793)
    require(notes, "200,880 case of 100308")
    check(
        dict(Counter(other) - got) == {"100308": 200880}
        and all(got[k] == v for k, v in other.items() if k != "100308"),
        "Other size shortfall",
    )
    return {
        "june_2021": early,
        "annual_purchases": purchases(folder, labels),
        "july_2024": late,
        "asked_and_awarded_2021_then_2024_in_cases": {
            "matched_24_300": compare(codes),
            **{k: compare([k]) for k in sorted(labels)},
        },
        "same_day_control_2021_maxima_6_10_cases": {k: got[k] for k in ("100313", "100315")},
    }
