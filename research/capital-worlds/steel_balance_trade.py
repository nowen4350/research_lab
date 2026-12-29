"""Trace the original import screen to two named coatings. All matching is in kg."""

import re
from collections import Counter, deque
from itertools import pairwise
from zipfile import ZipFile

from openpyxl import load_workbook
from trade_forecast_data import check, month, tag
from trade_forecast_forms_data import MAPS, parse_line

MONTHS = range(96, 190)  # Jan 2019 to Oct 2026, relative to Jan 2011
PLATE, FREE = "C29", "C29A"
TIN = {PLATE: "TIN PLATE", FREE: "TIN FREE STEEL"}


def zipname(t):
    return f"steelf-excel_{tag(t)}.zip"


def inherited():
    return [
        "stlstruc.txt",
        *(f"aisi{year}hts.xlsx" for year in MAPS),
        *map(zipname, MONTHS),
    ]


def classifications(folder):
    """Check group continuity as far as Census supplies maps. No backcast of HTS splits."""
    layout = (folder / "stlstruc.txt").read_text()
    check("NETTON" in layout and "METRICTON" in layout, "Missing physical units")
    union = set()
    for year in MAPS:
        book = load_workbook(folder / f"aisi{year}hts.xlsx", read_only=True, data_only=True)
        label = None
        rows = {desc: [] for desc in TIN.values()}
        for r in book.active.values:
            if r[0]:
                label = str(r[0]).strip()
            if label in rows and r[1]:
                check(r[2] == "C", "Expected carbon entry")
                rows[label].append(str(r[1]))
        book.close()
        tfs = ["7210500000"] if year == "012018" else ["7210500020", "7210500090"]
        check(
            sorted(rows[TIN[PLATE]]) == ["7210110000", "7210120000", "7212100000"]
            and sorted(rows[TIN[FREE]]) == tfs,
            f"Changed tin lines in {year}",
        )
        union.update(*rows.values())
    return union


def read_month(path, t, *, omit_japan=False):
    with ZipFile(path) as source:
        check(source.namelist().count("fstldata.txt") == 1, "Ambiguous final ZIP")
        lines = source.read("fstldata.txt").decode("latin1").splitlines()
    seen, cells = set(), set()
    kg, net = Counter(), Counter()
    for line in lines:
        country, (kind, group), desc, mass, _ = parse_line(line, t)
        cell = kind + group
        check((country, cell) not in seen, "Duplicate origin × steel group")
        seen.add((country, cell))
        check((country == "5880") == (line[5:35].strip() == "Japan"), "Japan code")
        if omit_japan and country == "5880":
            continue
        side = int(country != "5700")
        kg[cell, side] += mass
        if group in {"29", "29A"} or desc in TIN.values():
            check(TIN.get(cell) == desc, "Tin code or label mismatch")
            cells.add(cell)
            # Use the independent NETTON column for comparison with Table D-2.
            field = line[90:104]
            check(re.fullmatch(r"\d{10}\.\d{3}", field), "Unexpected NETTON")
            net[side] += int(field.replace(".", ""))
    check(cells == TIN.keys(), "Missing coating group")
    return kg, net, len(lines)


def changes(monthly):
    """Demand and inventories are unobserved. Preserve both gains and losses."""
    cells = sorted({c for v in monthly.values() for c, _ in v})
    deltas = []
    for t, current in monthly.items():
        if t - 12 not in monthly:
            continue
        previous = monthly[t - 12]
        deltas.append({c: tuple(current[c, s] - previous[c, s] for s in (0, 1)) for c in cells})
    return deltas


def is_offset(change):
    china = sum(c for c, _ in change.values())
    return china < 0 and china + sum(r for _, r in change.values()) >= 0


def credits(changes, age):
    """One use per unit. Pay rest-of-world declines first, include every month.

    Each cell holds a FIFO queue of positive y/y differences, never actual stock.
    Pre-2020 credit and borrowing from a later month are both zero.
    """
    check(age >= 0, "Negative age")
    queues = {c: deque() for c in changes[0]}
    for t, delta in enumerate(changes):
        matched = {}
        for c, (china, rest) in delta.items():
            q = queues[c]
            while q and q[0][0] < t - age:
                q.popleft()
            if rest > 0:
                q.append((t, rest))
            other_loss = max(0, -rest)
            need = other_loss + max(0, -china)
            used = 0
            while q and used < need:
                stamp, x = q.popleft()
                n = min(need - used, x)
                used += n
                if n < x:
                    q.appendleft((stamp, x - n))
            matched[c] = max(0, used - other_loss)
        yield matched


def screen(deltas):
    selected = [is_offset(d) for d in deltas]
    losses = [{c: max(0, -v[0]) for c, v in d.items()} for d in deltas]
    strict = list(credits(deltas, 0))
    unmatched = Counter()
    for keep, loss, paid in zip(selected, losses, strict, strict=True):
        if keep:
            unmatched.update({c: x - paid[c] for c, x in loss.items()})

    def total(panel, which, scope):
        return sum(
            x
            for keep, row in zip(which, panel, strict=True)
            if keep
            for c, x in row.items()
            if scope is None or c in scope
        )

    def summarize(mask, scope):
        loss = total(losses, mask, scope)
        return {
            "loss_kg": loss,
            "matched_kg_by_max_prior_months": {
                str(age): total(credits(deltas, age), mask, scope) for age in (0, 1, 3, 6)
            },
        }

    def tin_changes(d):
        return tuple(sum(d[c][s] for c in TIN) for s in (0, 1))

    events = [tin_changes(d) for d, k in zip(deltas, selected, strict=True) if k]
    return {
        "comparisons": len(selected),
        "offset_months": sum(selected),
        "top_unmatched": [[c, x] for c, x in unmatched.most_common(3)],
        "selected_all_steel": summarize(selected, None),
        "selected_two_coatings": summarize(selected, TIN),
        "all_months_all_steel": summarize([True] * len(selected), None),
        "all_months_two_coatings": summarize([True] * len(selected), TIN),
        "selected_two_coatings_china_falls": sum(c < 0 for c, _ in events),
        "of_which_two_coatings_also_offset": sum(c < 0 <= c + r for c, r in events),
    }


def fiscal(net, flags):
    """Twelve April to March observations, assigned to the year of the March end."""
    out = {}
    for y in range(2022, 2027):
        ts = [t for t in net if (d := month(t)).year + (d.month > 3) == y]
        check(len(ts) == 12 and all(t in flags for t in ts), f"Missing month in FY {y}")
        c, r = (sum(net[t][s] for t in ts) for s in (0, 1))
        out[str(y)] = {
            "china": c / 1000,
            "other": r / 1000,
            "both": (c + r) / 1000,
            "all_steel_offset_months": sum(flags[t] for t in ts),
        }
    return out


def sima_rows(rows):
    """Independent publication channel for Census. Exclude licenses even if newer."""
    (title,) = next(rows)
    check(
        "for Domestic Consumption" in title
        and "Quantity in Metric Tons" in title
        and "Through 6/12/2023" in title,
        "SIMA source",
    )
    check(
        not next(rows)
        and next(rows)
        == ("Country", "6 Steel Categories", "Category", "Source Name", "Date", "Value", "Volume"),
        "SIMA header",
    )
    categories = {"Carbon and Alloy Tin Plate": PLATE, "Carbon and Alloy Tin Free Steel": FREE}
    values = {}
    for row in rows:
        if not row or row[0] != "China" or row[2] not in categories or row[3] != "Census Data":
            continue
        stamp = row[4]
        key = (stamp.date(), categories[row[2]])
        n = row[6] * 1000
        check(
            stamp.day == 1 and n > 0 and abs(round(n) - n) < 1e-6 and key not in values,
            "SIMA units or duplicate",
        )
        values[key] = round(n)
    return values


def sima_compare(source, kg):
    book = load_workbook(source, read_only=True, data_only=True)
    try:
        values = sima_rows(book.active.values)
    finally:
        book.close()
    expected = {
        (month(t), c): k[c, 0] for t, k in kg.items() if "2001" <= tag(t) <= "2304" for c in TIN
    }
    check(
        len(expected) == 80 and expected.keys() == values.keys(), "SIMA dates or product coverage"
    )
    delta = [v - expected[k] for k, v in values.items()]
    return {
        "census_rows": len(expected),
        "differences": sum(x != 0 for x in delta),
        "absolute_difference_kg": sum(map(abs, delta)),
        "china_2022_h1_kg": sum(
            v for (d, _), v in values.items() if d.year == 2022 and d.month <= 6
        ),
        "china_2022_kg": sum(v for (d, _), v in values.items() if d.year == 2022),
    }


def trade(folder, china_d2, hts, sima):
    check(classifications(folder) == hts, "HTS union disagrees with D-2")
    kg, net = {}, {}
    count = 0
    for t in MONTHS:
        kg[t], net[t], n = read_month(folder / zipname(t), t)
        count += n
    deltas = changes(kg)
    audit = screen(deltas)
    check(len(deltas) == 82 and audit["offset_months"] == 11, "Changed event population")
    metric = audit["selected_all_steel"]
    check(
        (metric["loss_kg"], metric["matched_kg_by_max_prior_months"]["0"])
        == (223299038, 108247989),
        "Original kg match failed",
    )

    def period(prefix, months=12):
        ts = [t for t in MONTHS if tag(t).startswith(prefix) and int(tag(t)[-2:]) <= months]
        check(len(ts) == months, "Incomplete year or half")
        return [sum(net[t][s] for t in ts) for s in (0, 1)]

    chinese = [
        period(y, n)[0] for y, n in (("20", 12), ("21", 12), ("22", 12), ("22", 6), ("23", 6))
    ]
    # No conversion via dollar values, no replacement of either vintage.
    audit["d2_difference_thousandths_of_net_ton"] = [
        x - 1000 * y for x, y in zip(chinese, china_d2, strict=True)
    ]
    windows = {}
    for old, new in pairwise(range(19, 26)):
        for months in (6, 12):
            current = period(str(new), months)
            prev = period(str(old), months)
            windows[f"20{new}" + ("H1" if months == 6 else "")] = [
                x - y for x, y in zip(current, prev, strict=True)
            ]
    audit["yoy_two_coatings_thousandths_of_net_ton_china_rest"] = windows
    flags = dict(zip(MONTHS[12:], map(is_offset, deltas), strict=True))
    audit["two_coatings_fiscal_ending_march_net_tons"] = fiscal(net, flags)
    audit["sima"] = sima_compare(sima, kg)
    audit["detail_lines"] = count
    return (
        audit,
        kg,
        {t: (flags[t], *row[PLATE]) for t, row in zip(MONTHS[12:], deltas, strict=True)},
    )
