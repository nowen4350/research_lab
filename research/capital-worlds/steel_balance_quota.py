"""A buyer that expanded Chinese orders in 2018, and measurements that can disagree."""

import json
import re
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

from openpyxl import load_workbook
from steel_balance_mill import wits, world_exports
from steel_balance_plate import observation, radius
from steel_balance_sources import compact, number, pages, require
from steel_balance_specs import BUYER
from steel_balance_trade import FREE, PLATE, TIN, zipname
from trade_forecast_data import check, tag
from trade_forecast_forms_data import parse_line


def mass_fraction(on, total, ratio):
    """Sharp on-time mass fraction when largest item is at most ratio × smallest."""
    check(total > 0 and 0 <= on <= total and ratio >= 1, "Invalid items or mass ratio")
    late = total - on
    return F(on, on + ratio * late), F(ratio * on, ratio * on + late)


def item_log(text):
    require(text, "Company C:", "Total Items On Time %")
    (ytd,) = re.findall(r"2018 YTD (\d+) (\d+) (\d+)%", compact(text))
    rows = re.findall(r"^(\d+/\d+|Jan|Feb|Mar|1st QTR)\s+(\d+) +(\d+) +(\d+)%", text, re.M)
    stamps = [
        "12/31",
        "1/7",
        "1/14",
        "1/21",
        "1/28",
        "Jan",
        "2/4",
        "2/11",
        "2/18",
        "2/25",
        "Feb",
        "3/4",
        "3/11",
        "3/18",
        "3/25",
        "Mar",
    ]
    check([r[0] for r in rows] == stamps + ["1st QTR"], "Changed delivery weeks")
    month = []
    a = b = 0
    empty = 0
    for stamp, n, k, pct in rows:
        n, k, pct = map(int, (n, k, pct))
        check(
            0 <= k <= n
            and ((n == 0 and pct == 0) or n > 0 and abs(F(100 * k, n) - pct) <= F(1, 2)),
            "Invalid on-time count or percentage",
        )
        if "/" in stamp:
            a += n
            b += k
            empty += n == 0
        elif stamp == "1st QTR":
            check([n, k] == list(map(sum, zip(*month, strict=True))), "Invalid quarter")
            check(tuple(map(int, ytd)) == (n, k, pct), "Quarter differs from YTD")
        else:
            check((a, b) == (n, k), "Weekly total differs")
            month.append([a, b])
            a = b = 0
    return {
        "monthly_items_and_on_time": month,
        "quarter_items_and_on_time": [n, k],
        "empty_weeks": empty,
        "quarter_mass_fraction_at_size_ratio_two": [
            round(float(x), 6) for x in mass_fraction(k, n, 2)
        ],
    }


def yield_stress(home, foreign):
    """One-for-one sheet replacement. Rejections can all, partly or never be recovered."""
    check(0 <= foreign < home < 1, "Recheck rejection contrast")
    return {
        "equal_count_extra_accepted_foreign_per_10000_no_rework": round((home - foreign) * 10000),
        "domestic_extra_pct_to_match_no_rework": round(
            float(100 * (home - foreign) / (1 - home)), 4
        ),
        "domestic_recovery_pct_if_foreign_recovery_zero": round(
            float(100 * (1 - foreign / home)), 4
        ),
        "domestic_minus_foreign_per_10000_allow_rework": [
            -round(10000 * home),
            round(10000 * foreign),
        ],
    }


def old_filings(folder):
    with ZipFile(folder / "quant18.zip") as z:
        x = load_workbook(
            BytesIO(z.read("Steel-Microdata-June-17-rev.xlsx")), read_only=True, data_only=True
        )
    try:
        data = iter(x.active.values)
        header = next(data)
        check(header[:4] == ("id", "product_type", "hts", "company"), "Wrong older portal")
        rows = [dict(zip(header, row, strict=True)) for row in data if row[3] == BUYER]
    finally:
        x.close()
    check(len(rows) == len({r["id"] for r in rows}) == 3, "Check older petitions")
    check(
        sum(str(r["id"]).endswith("0019") or r["id"] == 19 for r in rows) == 1,
        "Missing original letter ID",
    )
    check(
        all(
            r["denied"] == 1
            and r["origin_1"] == "China"
            and r["quantity_1"] == r["total_amount"]
            and r["hts"] in (7210110000, 7210120000)
            and r["received_date"].endswith("/2018")
            for r in rows
        ),
        "Change in archive",
    )
    (amount,) = {r["quantity_1"] for r in rows}
    return {
        "requests": len(rows),
        "kg_each": amount,
        "denied_incomplete": sum(r["denied_incomplete"] for r in rows),
    }


def reviewed_fields(data, review):
    """Re-extract all six observations from the separately retrieved reader text."""
    check(sha256(data).hexdigest() == review["text_selection_sha256"], "Reader excerpt changed")
    first, quality, order = data.decode("utf8").splitlines()
    require(first, "2014", "Korea")
    require(quality, "cut sheets")
    require(order, "Shougang", "2016", "2017")
    (period,) = re.findall(r"\b[0-9]{4}-[0-9]{4}\b", quality)
    home, foreign, share = re.findall(r"([0-9]*\.[0-9]+)%", quality)
    ((qty, delivery),) = re.findall(
        r"purchase ([0-9,]+) metric tons .*?delivery in ([^.]+)\.", order
    )
    fields = dict(
        agreed_tonnes=qty,
        delivery_period=delivery,
        domestic_pct=home,
        import_pct=foreign,
        period=period,
        share_pct=share,
    )
    check(fields == review["fields"], "Letter and transcription differ")
    return fields


def accounts(folder):
    senate = pages(folder / "sen18.pdf")
    require(
        senate(17),
        "Seneca Foods Corporation",
        "35% of the 100,000 tons",
        "primarily from South Korea",
        "half of 2018 contracts",
    )
    require(
        senate(18),
        "domestic supplier able to fill the gap",
        "Chinese material",
        "expand orders",
        "Korean quota",
        "less than 50%",
        "4-6 weeks",
    )
    rejection = re.findall(
        r"Rejected domestic product is ([0-9.]+)% vs imported at ([0-9.]+)%", compact(senate(17))
    )
    (pair,) = rejection
    review = json.loads((folder / "seneca_2018_review.json").read_bytes())
    fields = reviewed_fields((folder / "seneca_2018_reader.txt").read_bytes(), review)
    home, foreign = (F(s) / 100 for s in pair)
    check(
        (home, foreign) == tuple(F(fields[k]) / 100 for k in ("domestic_pct", "import_pct"))
        and fields["period"] == "2014-2017"
        and review["unit"] == "rejected cut sheets"
        and fields["delivery_period"] == "2018 and early 2019",
        "Check sheet basis",
    )
    hearing = pages(folder / "sen18h.pdf")
    require(hearing(1), "JULY 24, 2018")
    require(hearing(122), "May 15, 2018", "Seneca Foods")
    require(
        hearing(124),
        "Company A:",
        "June orders for 1,000 tons",
        "remaining 500 tons needed to move to July",
    )
    require(hearing(125), "Company D:", "40% of the requested volume")
    require(
        hearing(39),
        "Independent Can Company",
        "additional orders",
        "2017- 12%",
        "2018- Year to date 18%",
        "85-90%",
    )
    return {
        "seneca_yield": yield_stress(home, foreign),
        "earlier_import_share_pct": float(fields["share_pct"]),
        "company_c": item_log(hearing(125)),
        "chinese_agreement_metric_tons": number(fields["agreed_tonnes"]),
        "early_applications": old_filings(folder),
    }


def releases(folder):
    out = {}
    totals = {}
    for y in (2017, 2018, 2019):
        text = pages(folder / f"tin{y}12.pdf")(4 if y < 2019 else 5)
        require(
            text,
            "American Iron and Steel Institute",
            "Tinplate (all forms)",
            "Metric tons",
            "TABLE 3",
        )
        lines = text.splitlines()
        (j,) = [i for i, x in enumerate(lines) if x.startswith("January ")]
        following = number(lines[j - 2].split()[-1]) * 1000
        if y == 2018:
            check(following == totals[2017], "New base shipments")
        if y == 2019:
            totals["2018_later"] = following
            break
        # Delete the tinplate waste column in these earlier editions.
        series = []
        for m, row in enumerate(lines[j : j + 12], 1):
            fields = row.split()
            check(len(fields) == 6, "Unexpected shipment width")
            item = observation(" ".join(fields[:1] + fields[2:]), y * 100 + m)
            series.append(item.shipments)
        out[y] = series
        total = lines[j + 12]
        check(total.startswith("January–December"), "Missing annual shipments")
        totals[y] = number(total.split()[-1]) * 1000
        check(
            abs(sum(series) - totals[y]) <= sum(map(radius, series)) + radius(totals[y]),
            "Recheck shipment rounding",
        )
    return out, {str(k): v for k, v in totals.items()}


def limits(folder):
    start = pages(folder / "quota9740.pdf")
    require(start(3), "South Korea since January 1, 2018")
    require(start(5), "May 1, 2018", "Quota amounts are calculated beginning on January 1")
    require(start(15), "SOUTH KOREA", "annual aggregate limits", "calendar year 2018")
    require(start(16), "9903.80.14", "9903.80.15")
    limits = {}
    for group, key in ((PLATE, "7210.12.00 or 7212.10.00"), (FREE, "7210.50.00")):
        (cell,) = re.findall(re.escape(key) + r"\.+ ([\d,]+) kg", compact(start(16)))
        limits[group] = number(cell)
    require(
        pages(folder / "quota9759.pdf")(3), "Beginning on July 1, 2018", "500,000 kg and 30 percent"
    )
    require(
        pages(folder / "quota9777.pdf")(2), "excluded from the applicable quantitative limitation"
    )
    return limits


def detail(folder):
    by_month = {}
    counts = Counter()
    for t in range(72, 96):
        with ZipFile(folder / zipname(t)) as z:
            lines = z.read("fstldata.txt").decode("latin1").splitlines()
        stamps = {s[151:153] + s[146:148] for s in lines}
        if tag(t) in {"1703", "1712"}:
            check(stamps == {tag(t - 1)}, "Revisit coverage")
            continue
        seen = set()
        kg = Counter()
        for row in lines:
            code, (kind, group), desc, mass, _ = parse_line(row, t)
            check((code == "5800") == (row[5:35].strip() == "Korea, South"), "Korea code")
            k = kind + group
            check((code, k) not in seen, "Duplicate product")
            seen.add((code, k))
            if k in TIN:
                check(TIN[k] == desc, "Coating mismatch")
                kg[k, {"5800": "korea", "5700": "china"}.get(code, "others")] += mass
        check({k for k, _ in kg} == set(TIN), "Missing coating")
        by_month[t] = kg
        counts["overlap" if t <= 80 else "additional"] += len(lines)
    return by_month, counts


def witnessed(data, ship):
    pairs = [m for m in range(12) if m + 72 in data]
    check(pairs == [m for m in range(12) if m not in (2, 11)], "Pair drift")

    def comparison(start, stop):
        selected = [m for m in pairs if start <= m < stop]
        changes = {
            c: sum(data[84 + m][PLATE, c] - data[72 + m][PLATE, c] for m in selected)
            for c in ("china", "korea", "others")
        }
        combined = sum(changes.values())
        mills = sum(ship[2018][m] - ship[2017][m] for m in selected)
        return {
            **changes,
            "matched_months": len(selected),
            "total": combined,
            "shipments": mills,
            "combined": mills + combined,
        }

    return {
        k: comparison(*window)
        for k, window in [
            ("paired", (0, 12)),
            ("pre", (0, 4)),
            ("possible_quota_months", (4, 12)),
            ("june", (5, 6)),
            ("after_letter", (7, 12)),
        ]
    }


def cross_check(folder, totals):
    data = {}
    for y in (2017, 2018):
        values = Counter()
        for c in ("721011", "721012", "721210", "721050"):
            group = FREE if c == "721050" else PLATE
            imports = wits((folder / f"witsM{y}{c}.html").read_text(), y, c, "Import")
            values[group] += imports["World"]
            values[group + "_china"] += imports["China"]
            missing = y == 2018 and c == "721011"
            check(missing == ("Korea, Rep." not in imports), "Partner coverage changed")
            if not missing:
                values[group + "_korea_reported"] += imports["Korea, Rep."]
            check(abs(2 * imports["World"] - sum(imports.values())) < 1000, "Check partner totals")
            if missing:
                values["korea_missing_721011_outer_max"] = imports["World"] - imports["China"]
                # A much tighter but conditional alternative. The world figure
                # and each partner must be additive with bounded measurement error.
                values["missing_721011_unallocated"] = 2 * imports["World"] - sum(imports.values())
                values["missing_721011_named_partners"] = len(imports) - 1
            values[group + "_exports"] += world_exports(
                (folder / f"wits{y}{c}.html").read_text(), y, c
            )
        data[str(y)] = dict(values)
    before, after = data["2017"], data["2018"]
    inc = after[PLATE] - before[PLATE]
    for v in ("2018", "2018_later"):
        change = inc + totals[v] - totals["2017"]
        wiggle = radius(totals[v]) + radius(totals["2017"])
        exp0, exp1 = before[PLATE + "_exports"], after[PLATE + "_exports"]
        data["flow_" + v] = {
            "gross": change,
            "net": change - exp1 + exp0,
            "outer": [change - exp1 - wiggle, change + exp0 + wiggle],
        }
    return data


def episode(folder):
    ship, totals = releases(folder)
    panel, n = detail(folder)
    return {
        "aisishipments": totals,
        "korean_limits": limits(folder),
        "detail_lines": dict(n),
        "census_pairs": witnessed(panel, ship),
        "korean_quarters": {
            g: [sum(panel[m][g, "korea"] for m in range(i, i + 3)) for i in range(84, 96, 3)]
            for g in TIN
        },
        "wits": cross_check(folder, totals),
        "buyers": accounts(folder),
    }
