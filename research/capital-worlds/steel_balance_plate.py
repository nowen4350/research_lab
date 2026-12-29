"""Census C29 and USGS Tin Table 3. Gross-flow diagnostics, never user receipts."""

import calendar
import json
import re
from collections import Counter
from dataclasses import dataclass

from steel_balance_sources import compact, number, pages, require
from trade_forecast_data import check, tag

# December in each year except the last. Separately compare issues for the two
# witnessed C29 offsets and the first unmeasurable one.
SOURCES = [*(y * 100 + 12 for y in range(2019, 2026)), 202609]
EVENTS = (202106, 202404, 202506)


@dataclass(frozen=True)
class Plate:
    production: int
    shipments: int | None


def observation(line, ym, *, column=True):
    """Return kilograms. Do not use tin content, tin intensity or waste."""
    fields = [x for x in line.split() if x not in {"r", "p"}]
    check(
        len(fields) == (5 if column else 4) and fields[0] == calendar.month_name[ym % 100],
        "Malformed plate date or coverage",
    )
    check(number(fields[2]) > 0 and re.fullmatch(r"\d+\.\d", fields[3]), "Plate units")
    gross = number(fields[1]) * 1000
    check(gross > 0, "No plate production")
    if ym >= 202405:
        if column:
            check(fields[4] == ("0" if ym <= 202412 else "NA"), "Recheck reporting stop")
        return Plate(gross, None)
    check(column, "Early shipment column missing")
    shipped = number(fields[4]) * 1000
    check(shipped > 0, "Missing pre-stop shipment")
    return Plate(gross, shipped)


def table(folder, edition):
    y, m = divmod(edition, 100)
    p = pages(folder / f"tin{edition}.pdf")
    body = p(4 if edition in (202006, 202304, 202609) else 5)
    require(
        body.lower(),
        "table 3",
        "tinplate production and shipments in the united states",
        "tinplate (all forms)",
        "metric tons",
        "production",
        str(y),
        str(y - 1),
    )
    if y < 2026:
        require(body, "American Iron and Steel Institute", "(gross weight)", "Shipments")
    else:
        require(p(1), "Tin in September 2026", "through November 23, 2026")
    # Prior-year tail precedes the current-year rows. Require exactly one January.
    lines = body.splitlines()
    (start,) = [i for i, r in enumerate(lines) if r.startswith("January ")]
    series = {
        y * 100 + i + 1: observation(lines[start + i], y * 100 + i + 1, column=y < 2026)
        for i in range(m)
    }
    total = lines[start + m].replace(" r ", " ").split()
    check(total[0].startswith(("January", "Total")), "No year-to-date total")
    check(
        abs(number(total[1]) * 1000 - sum(x.production for x in series.values()))
        <= 50000 * m + 500000,
        "Production rounding",
    )
    if y <= 2024:
        reported = number(total[-1]) * 1000
        observed = [x.shipments for x in series.values() if x.shipments is not None]
        check(
            abs(reported - sum(observed)) <= radius(reported) + sum(map(radius, observed)),
            "Shipment rounding",
        )
    older = [x for x in lines[:start] if x.startswith(calendar.month_name[m] + " ")]
    check(len(older) == 1, "Missing prior comparison")
    return series, observation(older[0], edition - 100, column=y < 2026)


def radius(kg):
    """Conditional on rounding to nearest three significant digits in metric tons."""
    return 10 ** (len(str(kg)) - 3) // 2


def surveys(folder):
    stop = pages(folder / "tin202501.pdf")(5)
    require(stop, "Beginning in May 2024, tinplate shipments were no longer reported by AISI.")
    require(
        (folder / "aisigloss.html").read_text(),
        "Tin-Free Steel",
        "Chromium-coated steel",
        "Tin Plate",
        "Thin sheet steel with a very thin coating of metallic tin",
    )
    series = {}
    for issue in SOURCES:
        new, prior = table(folder, issue)
        if issue - 100 in series:
            check(prior.shipments == series[issue - 100].shipments, "AISI overlap changed")
        series.update(new)
    counts = Counter(
        "published" if x.shipments is not None else "unavailable" for x in series.values()
    )
    check(counts == {"published": 64, "unavailable": 29}, "Plate panel length")
    p = compact(pages(folder / "tin202312.pdf")(5))
    require(p, "January–December 633,000 r 5,330 r 8.4 r 894,000")
    require(pages(folder / "tin202212.pdf")(5), "January–December 460,000 5,100 11.2 894,000")
    first = {}
    for issue in EVENTS:
        new, prior = table(folder, issue)
        check(prior == series[issue - 100], "Previous year comparison issue")
        for i in (issue - 100, issue):
            row = table(folder, i)[0][i] if i != issue else new[i]
            check(row.shipments == series[i].shipments, "Shipment issue disagreement")
            first[i] = row
    return series, first


def exports(path, ym):
    """Monthly HS6 aggregates. Ignore chromium even if printed as zero or estimated."""
    raw = json.loads(path.read_bytes())
    codes = {"721011", "721012", "721210"}
    weights = {}
    for x in raw["data"]:
        if x["cmdCode"] not in codes:
            continue
        fixed = {
            "period": str(ym),
            "reporterCode": 842,
            "partnerCode": 0,
            "partner2Code": 0,
            "flowCode": "X",
            "motCode": 0,
            "customsCode": "C00",
            "typeCode": "C",
            "freqCode": "M",
            "classificationCode": "H5" if ym < 202201 else "H6",
            "qtyUnitCode": 8,
        }
        check(all(x[k] == v for k, v in fixed.items()), "Export scope")
        check(
            x["isOriginalClassification"]
            and not x["isQtyEstimated"]
            and not x["isNetWgtEstimated"]
            and x["isAggregate"]
            and not x["isReported"]
            and x["qty"] == x["netWgt"] == int(x["netWgt"])
            and x["netWgt"] > 0
            and x["cmdCode"] not in weights,
            "Export quality",
        )
        weights[x["cmdCode"]] = int(x["netWgt"])
    check(weights.keys() == codes and raw["count"] == len(raw["data"]), "Export coverage")
    return sum(weights.values())


def export_range(gross, prior, current, x0, x1):
    """Keep each month's export content anywhere from zero up to all HS6 exports."""
    check(
        min(prior, current) > 0 and 0 <= x0 <= prior and 0 <= x1 <= current, "Export stress inputs"
    )
    rounding = radius(prior) + radius(current)
    return [gross - x1 - rounding, gross + x0 + rounding]


def summarize(records):
    """Exhaust same-month controls, including the opposite import and China signs."""

    def group(predicate):
        group = [r for r in records if predicate(r)]
        known = [r for r in group if r["gross"] is not None]
        fell = sum(r["gross"] < 0 for r in known)
        return {
            "months": len(group),
            "observed": len(known),
            "gross_fell": fell,
            "possible_falls": [fell, fell + len(group) - len(known)],
            "if_production_instead_fell_same_sample": sum(r["produced"] < 0 for r in known),
        }

    return {
        "all": group(lambda r: True),
        "original": group(lambda r: r["selected"]),
        "original_and_plate_offsets": group(lambda r: r["selected"] and r["offset"]),
        "plate_offsets": group(lambda r: r["offset"]),
        "plate_china_down_imports_down": group(lambda r: r["miss"]),
        "plate_china_not_down": group(lambda r: not (r["offset"] or r["miss"])),
    }


def monthly(folder, imports):
    """Annual differences use distinct levels for each exposure month. Never lead."""
    levels, first = surveys(folder)
    records = {}
    cases = {}
    for t, (selected, c, x) in imports.items():
        ym = int("20" + tag(t))
        a, b = levels[ym - 100], levels.get(ym)
        m = c + x
        s = None if b is None or b.shipments is None else b.shipments - a.shipments
        g = None if s is None else m + s
        p = None if b is None else m + b.production - a.production
        records[t] = dict(
            selected=selected, offset=c < 0 <= m, miss=c < 0 and m < 0, gross=g, produced=p
        )
        if selected and c < 0 <= m:
            check(ym in EVENTS, "Changed event selection")
            choice = {
                "china": c,
                "other": x,
                "combined": m,
                "shipment_change": s,
                "plus_production_period_issue": m
                + first[ym].production
                - first[ym - 100].production,
                "plus_production_year_end_issue": p,
                "plus_shipments": g,
            }
            if g is not None:
                ex = [exports(folder / f"comx{y}.json", y) for y in (ym - 100, ym)]
                choice.update(
                    exports_prior_current=ex,
                    if_export_overlap_and_rounding=export_range(g, a.shipments, b.shipments, *ex),
                    subtract_full_export_change=g + ex[0] - ex[1],
                    trailing_gross_change={
                        str(w): sum(records[t - i]["gross"] for i in range(w))
                        for w in (1, 3, 6, 12)
                    },
                )
            cases[str(ym)] = choice
    check(list(cases) == list(map(str, EVENTS)), "Missing matched event")
    return {"cases_kg": cases, "c29_comparisons": summarize(records.values())}
