"""Repeat the steel calculation with one later vintage. No new forecast or selection."""

import html
import json
import re
from collections import Counter, defaultdict
from fractions import Fraction

from openpyxl import load_workbook
from steel_balance_census import CN, CONS, DATES, ORIGINS, WORLD, read_report, reconcile
from steel_balance_districts import study as location_check
from steel_balance_sources import compact, require
from steel_balance_trade import MONTHS, TIN, changes, credits, is_offset, screen
from trade_forecast_data import check, tag
from trade_forecast_forms_data import MAPS

# AISI spreadsheet ids to FT900A text groups where a suffix or split matters.
# In the spreadsheets 4200 shares the last heading. There is no 42 in the ZIPs.
SUFFIX = {
    "0100": "1A",
    "0150": "1B",
    "0600": "6A",
    "0650": "6B",
    "1450": "14A",
    "2010": "20A",
    "2020": "20B",
    "2030": "20C",
    "2100": "21A",
    "2150": "21B",
    "2170": "21C&D",
    "2180": "21E",
    "2200": "22A",
    "2250": "22B",
    "2950": "29A",
    "3300": "33A",
    "3350": "33B",
    "4200": "41",
}
REBAR = "7228308010"
OTHER = {
    "7216610000",
    "7216690000",
    "7216910010",
    "7216910090",
    "7301201000",
    "7301205000",
    "7302300000",
    "7303000030",
    "7303000060",
    "7303000090",
}


def category(kind, raw):
    check(kind in {"A", "S", "C"} and re.fullmatch("[0-9]{4}", raw), "AISI type and category")
    check(raw in SUFFIX or raw.endswith("00"), "Unknown suffix")
    return kind + SUFFIX.get(raw, str(int(raw) // 100))


def products(old, folder):
    index = (folder / "uAISIlist.html").read_text()
    require(index, "aisi012018hts.xlsx", "aisi2022hts.xlsx")
    groups = defaultdict(set)
    for year in MAPS:
        b = load_workbook(old / f"aisi{year}hts.xlsx", read_only=True, data_only=True)
        try:
            seen = Counter()
            for row in b.active.values:
                h = str(row[1])
                if not h.isdigit():
                    continue
                check(len(h) == 10, "HTS width")
                seen[h] += 1
                groups[h].add(category(row[2], str(row[3])))
            check({h: n for h, n in seen.items() if n != 1} == {REBAR: 2}, "Recheck duplicate rows")
        finally:
            b.close()
    check(
        {h: v for h, v in groups.items() if len(v) != 1} == {REBAR: {"A14", "A15"}},
        "Ambiguous groups",
    )
    cross = {h: "A15" if h == REBAR else next(iter(gs)) for h, gs in groups.items()}
    page = compact(html.unescape(re.sub("<[^<>]+>", " ", (folder / "uSIMAhts.html").read_text())))
    start = page.index("STEEL MILL PRODUCTS - showing HTS codes")
    part = page[start : page.index("7302909000", start) + 10]
    codes = set(re.findall(r"\b\d{10}\b", part))
    require(
        part,
        "July 3rd, 2024",
        "Carbon and Alloy Reinforcing Bars",
        REBAR + " CONCRETE REINFORCING BARS/RODS",
    )
    check(codes == set(cross) - {"7209182510", "7209182580"} and len(codes) == 758, "Commerce list")
    check(cross["7302909000"] == "C41" and len(set(cross.values())) == 87, "Group scope")
    return cross


def requests(old, folder):
    cross = products(old, folder)
    directory = json.loads((folder / "uto_dict_i.json").read_bytes())
    hs = {
        x[-1].split()[0]
        for x in directory
        if "7206" <= x[-1][:4] < "7307" and x[-1].endswith("(kg)")
    }
    check(set(cross) <= hs and len(hs) == 1251, "Incomplete Census kg check")
    years = list(range(2019, 2027))

    def select(periods, codes):
        return {
            "dataset": "hs_dist_i",
            "page": 1,
            "itemsPerPage": 25,
            "paginateBy": "time",
            "commodities": sorted(codes),
            "district": ["all"],
            "countries": ["1", "5700"],
            "time": list(map(str, periods)),
            "measures": [CONS],
            "countrySubcode": ["all"],
            "rateProvision": ["all"],
        }

    return cross, {
        **{f"utosteel_{y}.json": select([t for t in DATES if t // 100 == y], cross) for y in years},
        "utosteel_annual.json": select(years, cross),
        "utomissing_annual.json": select(years, hs - set(cross)),
    }


def group(series, cross):
    """Use mutually exclusive categories. Monthly zeros are zeros of reported trade."""
    panel = {t: Counter() for t in MONTHS}
    lookup = {int("20" + tag(t)): t for t in MONTHS}
    for (ym, h, origin, f), q in series.items():
        check(f == CONS and origin in (CN, WORLD), "Use consumption quantities only")
        t, k = lookup[ym], cross[h]
        if origin == CN:
            check(q <= series.get((ym, h, WORLD, CONS), 0), "China exceeds world")
            panel[t][k, 0] += q
            panel[t][k, 1] -= q
        else:
            panel[t][k, 1] += q
    check(all(x and min(x.values()) >= 0 for x in panel.values()), "Incomplete world group")
    return panel


def sensitivity(rows):
    """Remove one selected offset at a time. No resampling interpretation."""
    offsets = [r for r in rows if is_offset(r)]
    totals = [
        (sum(max(0, -c) for c, _ in r.values()), sum(max(0, min(-c, b)) for c, b in r.values()))
        for r in offsets
    ]
    loss, paid = map(sum, zip(*totals, strict=True))
    shares = [Fraction(paid - b, loss - a) for a, b in totals]
    return {
        "drop_one_pct": [float(round(100 * x, 4)) for x in [min(shares), max(shares)]],
        "drop_one_above_half": sum(2 * v > 1 for v in shares),
        "months_above_half": sum(2 * b > a for a, b in totals),
    }


def sima_difference(folder, old, new):
    """A second publication of Census data. The dates are the same, reporting vintages differ."""
    b = load_workbook(folder / "simalong.xlsx", read_only=True, data_only=True)
    try:
        all_kg = Counter()
        for r in b.active.values:
            if not r or len(r) < 7 or r[3] != "Census Data":
                continue
            measured = r[6] * 1000
            stamp = r[4]
            check(stamp.day == 1 and abs(measured - round(measured)) < 1e-6, "SIMA volume")
            all_kg[(stamp.year - 2011) * 12 + stamp.month - 1] += round(measured)
    finally:
        b.close()
    check(sorted(all_kg) == list(range(108, 148)), "SIMA overlap")
    ts = range(120, 132)
    return [sum(sum(z[t].values()) for t in ts) for z in (old, new)] + [sum(all_kg[t] for t in ts)]


def channel(old, folder, kg, tin):
    cross, reports = requests(old, folder)
    series = {}
    for year in range(2019, 2027):
        n = f"utosteel_{year}.json"
        rows = read_report(folder, n, reports[n], ORIGINS)
        check(series.keys().isdisjoint(rows), "Overlap between years")
        series.update(rows)

    def annual(n):
        return read_report(folder, n, reports[n], ORIGINS)

    totals = annual("utosteel_annual.json")
    reconcile(series, totals, DATES[60:], ())
    extra = annual("utomissing_annual.json")
    check({key[1] for key in extra} == OTHER, "Revisit unmapped HTS items")
    current = group(series, cross)
    alternative = group(series, {**cross, REBAR: "A14"})
    hybrid = {}
    for t in MONTHS:
        ym = int("20" + tag(t))
        hybrid[t] = kg[t].copy()
        for c in TIN:
            x = current[t][c, 0]
            check(
                x == tin[ym, c, CN, CONS] and x + current[t][c, 1] == tin[ym, c, WORLD, CONS],
                "Independent quantity request",
            )
            for i in (0, 1):
                hybrid[t][c, i] = current[t][c, i]
    fresh = list(MONTHS[-10:])
    check(
        [tag(t) for t in fresh] == [f"26{i:02}" for i in range(1, 11)]
        and all(current[t] == kg[t] for t in fresh),
        "No match in 2026",
    )
    sets = [changes(z) for z in (kg, hybrid, current, alternative)]
    selected = [list(map(is_offset, x)) for x in sets]
    check(all(x == selected[0] for x in selected[1:]), "Event set changed")
    full = screen(sets[2])
    alt = screen(sets[3])
    latest_changes = {c: sum(current[t][c, 0] != kg[t][c, 0] for t in MONTHS) for c in TIN}
    contributions = {}
    for name, rows in (("final", sets[0]), ("later", sets[2])):
        totals_for = {}
        for groupname, scope in (
            ("both_coatings", set(TIN)),
            ("other_cells", set(cross.values()) - set(TIN)),
        ):
            loss = paid = 0
            for row, credit in zip(rows, credits(rows, 0), strict=True):
                if is_offset(row):
                    loss += sum(max(0, -row[k][0]) for k in scope)
                    paid += sum(credit[k] for k in scope)
            totals_for[groupname] = [loss, paid]
        contributions[name] = totals_for
    return current, {
        "location_check_kg": location_check(folder, reports, series, totals, cross, current, full),
        "codes": len(cross),
        "groups": len(set(cross.values())),
        "monthly_quantities": len(series),
        "annual_quantities": len(totals),
        "other_kg_codes_checked": len(reports["utomissing_annual.json"]["commodities"]),
        "other_active": len(OTHER),
        "exact_2026_months": len(fresh),
        "if_rebar_in_A14_instead_exact_2026_months": sum(kg[t] == alternative[t] for t in fresh),
        "if_rebar_in_A14_instead_loss_matched": [
            alt["selected_all_steel"]["loss_kg"],
            alt["selected_all_steel"]["matched_kg_by_max_prior_months"]["0"],
        ],
        "2021_final_later_sima": sima_difference(folder, kg, current),
        "original_offset_months_retained": sum(selected[0]),
        "changed_china_levels": latest_changes,
        "selected_loss_matched_kg": contributions,
        "if_only_coatings_updated": screen(sets[1])["selected_all_steel"],
        "original_spread": sensitivity(sets[0]),
        "later_spread": sensitivity(sets[2]),
        "later": full,
    }
