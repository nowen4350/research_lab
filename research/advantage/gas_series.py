"""Load the two dated calendars, Finnish consumption and ENTSOG physical records.

Use reported gas-day labels. The sources use different clock labels, so the
sensitivity check also aligns dates one day earlier and later. No zero filling.
"""

import csv
import json
import re
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

import summer
from openpyxl import load_workbook

from data.evidence import html_text

JULY = [d for d in summer.days(2022) if d.month == 7]
EE, FI, LV = "EE-TSO-0001", "FI-TSO-0003", "LV-TSO-0001"
BC = "ITP-00550"
POINTS = {
    "baltic": (FI, BC, "entry"),
    "exit": (EE, BC, "exit"),
    "imatra": (FI, "ITP-00024", "entry"),
    "varska": (EE, "ITP-00187", "entry"),
    "luhamaa": (EE, "ITP-00493", "entry"),
    "conexus-entry": (LV, "ITP-00493", "entry"),
    "conexus-exit": (LV, "ITP-00493", "exit"),
}
POINTS.update(july=POINTS["baltic"], firm=POINTS["baltic"])


def check(ok, text):
    if not ok:
        raise ValueError(text)


def span(start, stop):
    return [start + timedelta(days=i) for i in range((stop - start).days)]


def metadata(path):
    rows = json.loads(path.read_bytes())["operatorpointdirections"]
    for given in set(POINTS.values()):
        hits = [v for v in rows if point(v) == given]
        check(len(hits) == 1 and hits[0]["hasData"], "operator and point")


def point(r):
    return (r["operatorKey"], r["pointKey"], r["directionKey"])


def calendars(path):
    """Read the dated bulletin's two tables, independently of the frozen rule."""
    words = " ".join(html_text(path).split())

    tables = re.findall(r"(\d+\.\d+\.2022) (\d+\.\d+\.2022) (\d+,\d+)\*?", words)
    check(len(tables) == 10, "two schedules")
    for first, expected in [(0, summer.published), (5, lambda d: summer.S)]:
        caps = {}
        for start, end, value in tables[first : first + 5]:
            a, b = [datetime.strptime(x, "%d.%m.%Y").date() for x in (start, end)]
            for d in span(a, b + timedelta(days=1)):
                check(d not in caps, "repeated calendar day")
                caps[d] = int(Decimal(value.replace(",", ".")) * 1_000_000)
        check(caps == {d: expected(d) for d in summer.days(2022)}, "calendar coverage")


def demands(path):
    book = load_workbook(path, read_only=True, data_only=True)
    answer = {}
    try:
        for year in range(2020, 2027):
            start, col = (3, 2) if year <= 2021 else (2, 3)
            sheet = book[str(year)]
            stop = date(year + 1, 1, 1) if year in (2021, 2022) else date(year, 9, 1)
            expected = span(date(year, 1, 1), stop)
            title, units, basis = ("B1", "C2", "E1") if year <= 2021 else ("A1", "D1", "F1")
            if (
                sheet[title].value.strip() != "Gas consumption in Finland"
                or sheet[units].value != "GWh/day"
                or "Gross calorific value" not in sheet[basis].value
            ):
                raise ValueError("load definition changed")
            got = {}
            for day, value in sheet.iter_rows(
                min_row=start,
                max_row=start + len(expected) - 1,
                min_col=col,
                max_col=col + 1,
                values_only=True,
            ):
                if (
                    not isinstance(day, datetime)
                    or day.hour
                    or day.minute
                    or day.second
                    or day.date() in got
                    or not isinstance(value, (float, int))
                    or value < 0
                ):
                    raise ValueError("consumption row")
                got[day.date()] = int(
                    (Decimal(str(value)) * 1_000_000).quantize(Decimal(1), rounding=ROUND_HALF_UP)
                )
            if set(got) != set(expected):
                raise ValueError("unexpected load coverage")
            answer[year] = got
    finally:
        book.close()
    return answer


def wh(number):
    value = Decimal(str(number)) * 1000
    check(value.is_finite() and value >= 0 and value == int(value), "unusable watt-hours")
    return int(value)


def as_kwh(values):
    check(all(v % 1000 == 0 for v in values.values()), "kWh resolution")
    return {k: v // 1000 for k, v in values.items()}


def times(raw):
    return datetime.strptime(raw, "%Y-%m-%d %H:%M")


def rows_by_day(key, rows):
    """Daily physical records, or an interval carrying a constant technical rate."""
    firm = key == "firm"
    expected = POINTS[key]
    blank = key == "luhamaa"
    status = "" if blank or firm else "Provisional" if expected[0] == FI else "Confirmed"
    clock = 1 if blank else 7 if expected[0] == EE else 6
    out = {}
    for r in rows:
        check(
            point(r) == expected and r["periodType"] == "day" and r["unit"] == "kWh/d",
            "series scope",
        )
        check(r["indicator"] == ("Firm Technical" if firm else "Physical Flow"), "wrong indicator")
        check(r["flowStatus"] == status, "flow vintage")
        a, b = times(r["periodFrom"]), times(r["periodTo"])
        check(a < b and a.hour == b.hour == clock and a.minute == b.minute == 0, "gas period")
        check(firm or b - a == timedelta(days=1), "non-daily physical record")
        if blank:
            check(
                r["isNA"] == "1"
                and r["value"] == ""
                and "Conexus is providing data" in r["itemRemarks"],
                "missing operator referral",
            )
            value = None
        else:
            check(not r["isNA"] and r["value"] != "", "missing data")
            value = wh(r["value"])
        for d in span(a.date(), b.date()):
            check(d not in out, "overlapping gas days")
            out[d] = value
    return out


def ent_records(root):
    metadata(root / "entsog-meta.json")
    measures = {}
    for key in POINTS:
        with (root / (key + ".csv")).open(encoding="utf-8", newline="") as f:
            measures[key] = rows_by_day(key, csv.DictReader(f))
        start, stop = (
            (date(2022, 6, 29), date(2022, 8, 3))
            if key == "july"
            else (date(2022, 5, 1), date(2022, 9, 6 if key == "firm" else 3))
        )
        check(set(measures[key]) == set(span(start, stop)), "incomplete series " + key)
    # A second encoding and the larger query check date inclusion and revisions.
    raw = json.loads((root / "entry.json").read_bytes())["operationaldatas"]
    repeats = {}
    for r in raw:
        check(
            point(r) == POINTS["baltic"]
            and (r["indicator"], r["unit"], r["periodType"], r["flowStatus"])
            == ("Physical Flow", "kWh/d", "day", "Provisional"),
            "JSON series",
        )
        a, b = [datetime.fromisoformat(r[k]) for k in ("periodFrom", "periodTo")]
        check(
            a.hour == 6
            and not a.minute
            and a.utcoffset() == timedelta(hours=2)
            and b - a == timedelta(days=1)
            and a.date() not in repeats,
            "JSON dates",
        )
        repeats[a.date()] = wh(r["value"])
    check(set(repeats) == set(JULY + [date(2022, 8, 1)]), "JSON coverage")
    for d, v in repeats.items():
        check(measures["july"][d] == measures["baltic"][d] == v, "conflicting entry data")
    return measures
