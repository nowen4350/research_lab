"""Follow TVA turbines from first grid synchronization to metered output and area load.

Without arguments, recompute grid.json from the public aggregates in grid-inputs.json.
With --check DIR, first rebuild those aggregates from the private extracts, verify every
byte digest and locate each quoted passage. With --build SOURCES --into DIR, remake the
seven extracts from the original EPA and EIA files. Nothing here uses the network.
"""

import csv
import datetime as dt
import hashlib
import json
import re
import statistics as st
import sys
import zipfile
from argparse import ArgumentParser
from calendar import monthrange
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
NEW = {"Colbert": 47, "Paradise": 1378, "Johnsonville": 3406}
CAPABILITY = {"Colbert": 663.0, "Paradise": 663.0, "Johnsonville": 530.0}
PEAKS = 100
UNIT_26 = "2025-08-20"
# First twelve whole months in which every unit of the project has EPA values.
YEAR_ONE = {"Colbert": "2023-12", "Paradise": "2024-03", "Johnsonville": "2025-08"}


def load(name):
    return json.loads((HERE / name).read_text())


def day(text):
    return dt.date.fromisoformat(text)


def add_months(month, n):
    y, m = map(int, month.split("-"))
    k = y * 12 + m - 1 + n
    return f"{k // 12}-{k % 12 + 1:02d}"


def hours(month):
    return 24 * monthrange(*map(int, month.split("-")))[1]


def rows(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def project(unit):
    return {"CCT": "Colbert", "PCC": "Paradise", "JCT": "Johnsonville", "CUG": "Cumberland"}[
        unit[:3]
    ]


def number(text):
    """A blank is a missing report. It must never become a zero."""
    return None if text in ("", None) else float(text)


EPA_UNITS = (
    {("47", f"CCT{i}") for i in (9, 10, 11)}
    | {("1378", f"PCC{i}") for i in (5, 6, 7)}
    | {("3406", f"JCT{i}") for i in range(21, 31)}
)
OPEN_UNITS = {("3399", "CUG1"), ("3399", "CUG2")} | {("3393", f"ACT{i}") for i in range(21, 27)}
OLDER_UNITS = {("3406", f"JCT{i}") for i in range(1, 20)}
AREA_FIELDS = {
    "demand_raw": "Demand (MW)",
    "demand": "Demand (MW) (Adjusted)",
    "net_generation": "Net Generation (MW) (Adjusted)",
    "interchange": "Total Interchange (MW) (Adjusted)",
    "gas": "Net Generation (MW) from Natural Gas (Adjusted)",
}


def epa_rows(path):
    """EPA rows for the named TVA units. Skip other lines before parsing them."""
    marks = ('"CCT', '"PCC', '"JCT', '"CUG')
    with path.open(newline="") as f:
        header = next(csv.reader([next(f)]))
        kept = (line for line in f if any(m in line for m in marks))
        return [
            r
            for r in csv.DictReader(kept, fieldnames=header)
            if (r["Facility ID"], r["Unit ID"]) in EPA_UNITS | OLDER_UNITS | OPEN_UNITS
        ]


def daily_rows(path):
    return [
        (
            r["Facility ID"],
            r["Unit ID"],
            r["Date"],
            r["Sum of the Operating Time"],
            r["Gross Load (MWh)"],
        )
        for r in epa_rows(path)
    ]


def hourly_rows(path):
    return [
        (
            r["Facility ID"],
            r["Unit ID"],
            f"{r['Date']}T{int(r['Hour']):02d}",
            r["Operating Time"],
            r["Gross Load (MW)"],
        )
        for r in epa_rows(path)
        if (r["Facility ID"], r["Unit ID"]) in EPA_UNITS
    ]


def area_rows(path):
    """EIA stamps the UTC end of each hour. EPA stamps the Central Standard start."""
    out = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["Balancing Authority"] == "TVA":
                end = dt.datetime.strptime(r["UTC Time at End of Hour"], "%m/%d/%Y %I:%M:%S %p")
                hour = (end - dt.timedelta(hours=7)).strftime("%Y-%m-%dT%H")
                out.append((hour, *(r[c].replace(",", "") for c in AREA_FIELDS.values())))
    return out


def sheet(source, name):
    import openpyxl

    book = openpyxl.load_workbook(source, read_only=True, data_only=True)
    title = next(s for s in book.sheetnames if s.startswith(name))
    header = None
    for row in book[title].iter_rows(values_only=True):
        if header:
            yield dict(zip(header, row, strict=False))
        elif row and ("Plant Id" in row or "Plant ID" in row):
            header = [" ".join(str(c).split()) for c in row]


def plant_rows(path):
    """EIA-923 page 1, net generation by prime mover and fuel at the four plants."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if "2_3_4" in n)
        with z.open(name) as f:
            return [
                [
                    int(path.stem[-4:]),
                    r["Plant Id"],
                    r["Reported Prime Mover"],
                    r["Reported Fuel Type Code"],
                    r.get("Respondent Frequency"),
                    [v for k, v in r.items() if k.startswith("Netgen")],
                ]
                for r in sheet(f, "Page 1 Gen")
                if r["Plant Id"] in (*NEW.values(), 3399)
            ]


def list_rows(path):
    """EIA-860M Planned sheet, natural gas units at Johnsonville and Cumberland."""
    return [
        {
            "vintage": f"{path.stem[-4:]}-11",
            "plant": r["Plant ID"],
            "generator": str(r["Generator ID"]),
            "nameplate_mw": r["Nameplate Capacity (MW)"],
            "summer_mw": r["Net Summer Capacity (MW)"],
            "year": r["Planned Operation Year"],
            "month": r["Planned Operation Month"],
            "status": re.match(r"\((\w+)\)", r["Status"])[1],
        }
        for r in sheet(path, "Planned")
        if r["Plant ID"] in (3406, 3399) and r["Energy Source Code"] == "NG"
    ]


def facility_rows(path):
    return [
        (
            f"{r['Facility ID']}|{r['Unit ID']}",
            {
                "year": int(path.stem[-4:]),
                "sync": r["Commercial Operation Date"],
                "status": r["Operating Status"],
            },
        )
        for r in rows(path)
        if (r["Facility ID"], r["Unit ID"]) in EPA_UNITS | OPEN_UNITS
    ]


def build(sources, target):
    """Remake every private extract from the files named in grid-files.json."""
    upstream = load("grid-files.json")["upstream"]
    for name, record in upstream.items():
        digest(sources / name, record)
    target.mkdir(parents=True, exist_ok=True)
    kinds = {
        "emissions-hourly": hourly_rows,
        "emissions-daily": daily_rows,
        "EIA930": area_rows,
        "f923": plant_rows,
        "november": list_rows,
        "facility": facility_rows,
    }
    found = {k: [] for k in kinds}
    with ProcessPoolExecutor(6) as pool:
        jobs = [
            (k, pool.submit(kinds[k], sources / name))
            for k in kinds
            for name in sorted(upstream)
            if name.startswith(k)
        ]
        for kind, job in jobs:
            found[kind] += job.result()

    def table(name, header, body):
        with (target / name).open("w", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(header)
            out.writerows(sorted(body))

    daily = found["emissions-daily"]
    head = ["plant", "unit"]
    table(
        "units-daily.csv",
        [*head, "date", "hours", "gross_mwh"],
        [r for r in daily if r[:2] in EPA_UNITS | OPEN_UNITS],
    )
    table(
        "johnsonville-older.csv",
        ["unit", "date", "hours", "gross_mwh"],
        [r[1:] for r in daily if r[:2] in OLDER_UNITS and r[2] >= "2024-06"],
    )
    table("units-hourly.csv", [*head, "hour_cst", "op_time", "gross_mw"], found["emissions-hourly"])
    table("area-hourly.csv", ["hour_cst", *AREA_FIELDS], found["EIA930"])
    facility = defaultdict(list)
    for key, version in found["facility"]:
        facility[key].append(version)
    for name, value in (
        ("facility.json", dict(sorted(facility.items()))),
        ("plant-monthly.json", found["f923"]),
        ("inventory.json", found["november"]),
    ):
        (target / name).write_text(json.dumps(value, indent=0) + "\n")


def extract(root):
    """Rebuild the public aggregates from the private extracts."""
    daily = defaultdict(lambda: [0.0, 0, 0])
    first = {}
    seen = set()
    overlap = 0.0
    for r in rows(root / "units-daily.csv"):
        key = r["unit"], r["date"]
        if key in seen:
            raise ValueError(f"Duplicate unit day {key}")
        seen.add(key)
        cell = daily[r["unit"], r["date"][:7]]
        if number(r["hours"]) is None:
            cell[2] += 1
            continue
        cell[1] += 1
        cell[0] += number(r["gross_mwh"]) or 0.0
        if r["unit"] == "JCT26" and r["date"] < UNIT_26:
            overlap += number(r["gross_mwh"]) or 0.0
        if (number(r["gross_mwh"]) or 0) > 0:
            first[r["unit"]] = min(first.get(r["unit"], "9999"), r["date"])
    monthly = defaultdict(dict)
    for (unit, month), (mwh, reported, blank) in sorted(daily.items()):
        monthly[unit][month] = {"mwh": round(mwh, 2), "days": reported, "blank_days": blank}

    area = {}
    for r in rows(root / "area-hourly.csv"):
        if r["hour_cst"] in area:
            raise ValueError("Duplicate area hour")
        area[r["hour_cst"]] = {k: float(v) for k, v in r.items() if k != "hour_cst" and v}
    months = defaultdict(lambda: defaultdict(float))
    for hour, r in area.items():
        cell = months[hour[:7]]
        cell["hours"] += 1
        for k in ("demand", "net_generation", "interchange", "gas"):
            cell[k + "_gwh"] += r[k] / 1000 if k in r else 0
            cell[k + "_missing"] += k not in r
    area_monthly = {
        m: {k: round(v, 3) for k, v in cell.items() if not k.endswith("_missing") or v}
        for m, cell in sorted(months.items())
        if cell["hours"] >= hours(m) - 2
    }

    unit_hours = defaultdict(dict)
    for r in rows(root / "units-hourly.csv"):
        if r["unit"] in unit_hours[r["hour_cst"]]:
            raise ValueError("Duplicate unit hour")
        # A reported zero operating time has a blank load. That is a genuine zero.
        op = number(r["op_time"])
        unit_hours[r["hour_cst"]][r["unit"]] = (
            None if op is None else op * (number(r["gross_mw"]) or 0.0)
        )
    peaks, offsets = {}, {}
    for year in ("2024", "2025", "2026"):
        top = sorted(((r["demand"], h) for h, r in area.items() if h[:4] == year), reverse=True)
        peaks[year] = []
        for demand, hour in top[:PEAKS]:
            line = {
                "hour_cst": hour,
                "demand_mw": demand,
                "interchange_mw": area[hour].get("interchange"),
            }
            for name in NEW:
                units = [u for u in first if project(u) == name]
                values = [unit_hours[hour].get(u) for u in units]
                line[name] = None if None in values else round(sum(values), 1)
            peaks[year].append(line)

        offsets[year] = {}
        for name in NEW:
            units = [u for u in first if project(u) == name]
            offsets[year][name] = {}
            for shift in (-1, 0, 1):
                moved = [
                    (dt.datetime.strptime(h, "%Y-%m-%dT%H") + dt.timedelta(hours=shift)).strftime(
                        "%Y-%m-%dT%H"
                    )
                    for _, h in top[:PEAKS]
                ]
                values = [[unit_hours[h].get(u) for u in units] for h in moved]
                known = [sum(v) for v in values if None not in v]
                offsets[year][name][str(shift)] = [len(known), round(sum(known), 1)]

    facility = json.loads((root / "facility.json").read_text())
    sync, planned = {}, {}
    for key, versions in facility.items():
        dates = {v["sync"] for v in versions}
        if len(dates) != 1:
            raise ValueError(f"Revised synchronization date for {key}")
        # EPA keeps planned dates here too. Only an operating unit has reached the grid.
        running = max(versions, key=lambda v: v["year"])["status"].startswith("Operating")
        (sync if running else planned)[key.split("|")[1]] = dates.pop()
    plant = [
        {"year": y, "plant": p, "mover": m, "frequency": q, "net_mwh": v}
        for y, p, m, f, q, v in json.loads((root / "plant-monthly.json").read_text())
        if f == "NG" and p == NEW["Paradise"] and m == "GT"
    ]
    other = defaultdict(float)
    for r in rows(root / "johnsonville-older.csv"):
        other[r["date"][:7]] += (number(r["gross_mwh"]) or 0.0) / 1000
    total = defaultdict(float)
    for y, p, m, _, _, v in json.loads((root / "plant-monthly.json").read_text()):
        if p == NEW["Johnsonville"] and m == "GT":
            for i, x in enumerate(v):
                if isinstance(x, (int, float)):
                    total[f"{y}-{i + 1:02d}"] += x / 1000
    lists = [
        r
        for r in json.loads((root / "inventory.json").read_text())
        if (r["plant"] == NEW["Johnsonville"] and r["vintage"] == "2024-11")
        or (r["plant"] == 3399 and r["vintage"] >= "2025-11")
    ]
    return {
        "epa_first_grid_date": dict(sorted(sync.items())),
        "epa_date_passed_still_future": dict(sorted(planned.items())),
        "epa_first_reported_load": dict(sorted(first.items())),
        "epa_unit_months": dict(monthly),
        "area_months": area_monthly,
        "peak_hours": peaks,
        "peak_hours_shifted": offsets,
        "johnsonville_unit_26_metered_before_commercial_mwh": round(overlap, 2),
        "eia923_paradise_gt": plant,
        "eia923_cumberland_2026": sorted(
            {
                f"{m} {f}"
                for y, p, m, f, _, _ in json.loads((root / "plant-monthly.json").read_text())
                if (y, p) == (2026, 3399)
            }
        ),
        "johnsonville_months": {
            m: {"eia_plant_net_gwh": round(total[m], 3), "epa_older_gross_gwh": round(other[m], 3)}
            for m in sorted(other)
            if m >= "2024-06"
        },
        "eia860m_plans": lists,
    }


def predicted(starts, loading, months, capability):
    """Energy by month if each unit starts mid-day on its date at one fixed loading."""
    out = 0.0
    for start in starts:
        if start is None:
            continue
        for m in months:
            y, k = map(int, m.split("-"))
            days = monthrange(y, k)[1]
            begin = day(f"{m}-01")
            active = min(days, max(0, days - max(0, (start - begin).days)))
            out += active * 24 * capability * loading / 1000
    return out


def analyze(data, filings):
    commercial = filings["commercial_dates"]
    sync = data["epa_first_grid_date"]
    observed = sorted(data["epa_first_reported_load"])
    chain = {}
    for u in sorted(sync):
        c = commercial.get(u)
        f = data["epa_first_reported_load"].get(u)
        chain[u] = {
            "project": project(u),
            "first_grid": sync[u],
            "commercial": c,
            "first_epa_load": f,
            "days_grid_to_commercial": (day(c) - day(sync[u])).days if c else None,
            "days_grid_to_epa_load": (day(f) - day(sync[u])).days if f else None,
            "censored_days": None if c else (day(filings["as_of"]) - day(sync[u])).days,
        }
    lags = {
        name: sorted(
            v["days_grid_to_commercial"]
            for v in chain.values()
            if v["project"] == name and v["commercial"]
        )
        for name in NEW
    }

    unit_months = data["epa_unit_months"]

    def output(name, month):
        cells = [unit_months[u].get(month) for u in observed if project(u) == name]
        if any(c is None or c["blank_days"] for c in cells):
            return None
        return sum(c["mwh"] for c in cells) / 1000

    first_year = {}
    for name, start in YEAR_ONE.items():
        ms = [add_months(start, i) for i in range(12)]
        values = [output(name, m) for m in ms]
        if None in values:
            raise ValueError(f"Incomplete first year for {name}")
        flat = [CAPABILITY[name] * hours(m) / 1000 for m in ms]
        loads = [v / f for v, f in zip(values, flat, strict=True)]
        first_year[name] = {
            "from": ms[0],
            "through": ms[-1],
            "gross_gwh": round(sum(values), 1),
            "full_output_gwh": round(sum(flat), 1),
            "loading_pct": round(100 * sum(values) / sum(flat), 1),
            "month_min_pct": round(100 * min(loads), 1),
            "month_max_pct": round(100 * max(loads), 1),
        }

    # Score the promised calendars on Johnsonville with information from the other two plants.
    units = [f"JCT{i}" for i in range(21, 31)]
    lag = round(st.median(lags["Colbert"] + lags["Paradise"]))
    promise = filings["johnsonville_promises"]
    calendars = {
        "court_record_december_2024": [day(promise["court"])] * 10,
        "offering_circular_april_2025": [day(promise["circular"])] * 10,
        "eia_november_2024_list": [day(promise["eia"])] * 10,
        "first_grid_plus_other_plants_lag": [day(sync[u]) + dt.timedelta(lag) for u in units],
        "actual_commercial": [day(commercial[u]) for u in units],
    }
    window = [add_months("2024-12", i) for i in range(13)]
    metered = sum(unit_months[u].get(m, {"mwh": 0})["mwh"] / 1000 for u in units for m in window)
    # Unit 26 reported to EPA for four weeks before its commercial date. Count that once.
    overlap = data["johnsonville_unit_26_metered_before_commercial_mwh"] / 1000
    printed = filings["test_energy_printed"]
    quarters = printed["johnsonville_by_quarter"]
    totals = {
        "epa_only": metered,
        # Read literally, the test energy is 0.099 GWh in all, so no overlap can be removed.
        "tva_unit_as_printed": metered + sum(quarters.values()) / 1000,
        "tva_unit_read_as_gwh": metered + sum(quarters.values()) - overlap,
    }
    peer = filings["peer_simple_cycle_loading"]
    scored = {}
    for name, starts in calendars.items():
        misses = [abs((s - day(commercial[u])).days) for s, u in zip(starts, units, strict=True)]
        scored[name] = {
            "mean_absolute_date_error_days": round(st.mean(misses), 1),
            "gwh_at_full_output": round(predicted(starts, 1.0, window, 53.0), 1),
            "gwh_at_peer_loading": round(predicted(starts, peer, window, 53.0), 1),
        }
        scored[name]["peer_model_minus_total_gwh"] = {
            k: round(predicted(starts, peer, window, 53.0) - v, 1) for k, v in totals.items()
        }

    eia = {
        f"{r['year']}-{i + 1:02d}": v
        for r in data["eia923_paradise_gt"]
        for i, v in enumerate(r["net_mwh"])
        if isinstance(v, (int, float))
    }
    both = [m for m in eia if m >= "2024-04" and output("Paradise", m) is not None]
    early = ["2024-02", "2024-03"]
    crosscheck = {
        "months": len(both),
        "eia_net_gwh": round(sum(eia[m] for m in both) / 1000, 1),
        "epa_gross_gwh": round(sum(output("Paradise", m) for m in both), 1),
        "early_eia_net_mwh": sum(eia[m] for m in early),
        "early_epa_gross_mwh": round(
            sum(
                unit_months[u][m]["mwh"]
                for u in observed
                if project(u) == "Paradise"
                for m in early
            )
        ),
    }
    net_ratio = crosscheck["eia_net_gwh"] / crosscheck["epa_gross_gwh"]
    monthly_ratio = [eia[m] / 1000 / output("Paradise", m) for m in both]
    crosscheck["monthly_ratio_range"] = [
        round(min(monthly_ratio), 3),
        round(max(monthly_ratio), 3),
    ]
    crosscheck["ratio"] = round(crosscheck["eia_net_gwh"] / crosscheck["epa_gross_gwh"], 4)

    def units_of(name):
        return [u for u in observed if project(u) == name]

    peaks = {}
    for year, lines in data["peak_hours"].items():
        peaks[year] = {
            "hours": len(lines),
            "mean_demand_mw": round(st.mean(x["demand_mw"] for x in lines), 1),
            "mean_net_import_mw": round(-st.mean(x["interchange_mw"] for x in lines), 1),
            "top_hour": lines[0],
        }
        for name in NEW:
            values = [x[name] for x in lines if x[name] is not None]
            starts = sorted(commercial[u] for u in units_of(name))
            blank = [x["hour_cst"][:10] for x in lines if x[name] is None]
            peaks[year][name] = {
                "observed_hours": len(values),
                "unknown_before_first_service": sum(d < starts[0] for d in blank),
                "unknown_after_first_service": sum(d >= starts[0] for d in blank),
            }
            if values:
                cap = CAPABILITY[name]
                known, full = sum(values), cap * len(lines)
                peaks[year][name] |= {
                    "mean_mw": round(st.mean(values), 1),
                    "mean_pct": round(100 * st.mean(values) / cap, 1),
                    "min_mw": min(values),
                    "hours_below_half": sum(v < cap / 2 for v in values),
                    "all_hours_pct_bounds": [
                        round(100 * known / full, 1),
                        round(100 * (known + cap * len(blank)) / full, 1),
                    ],
                    "mean_pct_at_paradise_net_ratio": round(
                        100 * st.mean(values) * net_ratio / cap, 1
                    ),
                    "mean_pct_unit_clock_shifted": {
                        k: round(100 * mwh / n / cap, 1)
                        for k, (n, mwh) in data["peak_hours_shifted"][year][name].items()
                        if n
                    },
                }

    area = data["area_months"]

    def span(start, n, field):
        return sum(area[add_months(start, i)][field] for i in range(n)) / 1000

    def new_energy(name, start, n):
        """TWh for a fully reported span, else None. Blank reports stay unknown."""
        values = [output(name, add_months(start, i)) for i in range(n)]
        return None if None in values else sum(values) / 1000

    increments = []
    for start, n in (("2024-07", 12), ("2025-07", 12), ("2026-01", 6)):
        before = add_months(start, -12)
        change = {}
        for name in NEW:
            old, now = new_energy(name, before, n), new_energy(name, start, n)
            change[name] = None if None in (old, now) else round(now - old, 3)
        increments.append(
            {
                "from": start,
                "months": n,
                "demand_twh": round(span(start, n, "demand_gwh"), 3),
                "demand_change_twh": round(
                    span(start, n, "demand_gwh") - span(before, n, "demand_gwh"), 3
                ),
                "net_import_change_twh": round(
                    span(before, n, "interchange_gwh") - span(start, n, "interchange_gwh"), 3
                ),
                "gas_change_twh": round(span(start, n, "gas_gwh") - span(before, n, "gas_gwh"), 3),
                "new_unit_gross_change_twh": change,
            }
        )

    # Unit 20 also makes steam, so its EPA load does not measure electricity alone. Leave it
    # out and ask how far the plant total moves while the new units were testing.
    gap = {
        m: v["eia_plant_net_gwh"]
        - v["epa_older_gross_gwh"]
        - sum(unit_months[u].get(m, {"mwh": 0})["mwh"] for u in units) / 1000
        for m, v in data["johnsonville_months"].items()
    }
    testing = [add_months("2024-11", i) for i in range(7)]
    before_test = [add_months("2024-06", i) for i in range(5)]
    after_test = [add_months("2025-06", i) for i in range(5)]
    single = [gap[m] for m in before_test + after_test]
    by_quarter = {}
    for q in ("2024-10", "2025-01", "2025-04"):
        ms = [m for m in testing if q <= m < add_months(q, 3)]
        base = st.mean(gap[m] for m in before_test) * len(ms)
        by_quarter[q] = round(sum(gap[m] for m in ms) - base, 1)
    hidden = {
        name: round(sum(gap[m] for m in testing) - 7 * st.mean(gap[m] for m in base), 1)
        for name, base in (("baseline_before", before_test), ("baseline_after", after_test))
    }

    test_days = (day(filings["fiscal_2026_end"]) - day(sync["CUG1"])).days + 1
    supply = filings["supply_million_kwh"]
    return {
        "chain": chain,
        "overdue_days": {
            u: (day(filings["as_of"]) - day(d)).days
            for u, d in data["epa_date_passed_still_future"].items()
        },
        "lags_days": lags,
        "borrowed_lag_days": lag,
        "first_metered_year": first_year,
        "johnsonville_calendars": {
            "window": [window[0], window[-1]],
            "output_gwh": {k: round(v, 3) for k, v in totals.items()},
            "unit_26_epa_before_commercial_gwh": round(overlap, 3),
            "scores": scored,
        },
        "peak_hours": peaks,
        "area_increments": increments,
        "fiscal_supply_change_twh": {
            y: {k: round((supply[y][k] - supply[p][k]) / 1000, 3) for k in supply[y]}
            for p, y in (("2024", "2025"), ("2025", "2026"))
        },
        "cumberland": {
            "days_after_first_grid_in_fiscal_2026": test_days,
            "mean_test_output_mw_if_gwh": round(printed["cumberland"] * 1000 / (test_days * 24), 1),
            "listed_unit_1_year_november_2026": sorted(
                {
                    r["year"]
                    for r in data["eia860m_plans"]
                    if r["vintage"] == "2026-11" and r["generator"] in ("CTG1", "STG1")
                }
            ),
        },
        "eia_epa_paradise": crosscheck,
        "johnsonville_test_energy_gwh": {
            "monthly_gap": {m: round(v, 1) for m, v in gap.items()},
            "estimate": hidden,
            "single_month_baseline_bounds": [
                round(sum(gap[m] for m in testing) - 7 * max(single), 1),
                round(sum(gap[m] for m in testing) - 7 * min(single), 1),
            ],
            "eia_excess_by_quarter": by_quarter,
            "tva_by_quarter_as_printed": quarters,
            "epa_unit_26_before_service_gwh": round(overlap, 3),
            "epa_unit_26_over_literal_total": round(overlap / (sum(quarters.values()) / 1000), 1),
        },
    }


def digest(path, record):
    with path.open("rb") as f:
        same = path.stat().st_size == record["bytes"]
        if not same or hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]:
            raise ValueError(f"Changed input {path.name}")


def verify(root, manifest):
    """Bytes first, then the passage behind every hand-entered number."""
    sys.path.insert(0, str(ROOT))
    from data.evidence import anchors, archived

    for name, record in manifest["extracts"].items():
        digest(root / name, record)
    for key, record in manifest["documents"].items():
        anchors(archived(root, key, record), record)
    return len(manifest["extracts"]), len(manifest["documents"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, metavar="DIR")
    parser.add_argument("--verify-sources", type=Path, metavar="SOURCES")
    parser.add_argument("--build", type=Path, metavar="SOURCES")
    parser.add_argument("--into", type=Path, metavar="DIR")
    parser.add_argument("--write", action="store_true", help="refresh the public JSON files")
    args = parser.parse_args()
    if args.verify_sources:
        manifest = load("grid-files.json")
        with TemporaryDirectory() as temp:
            target = Path(temp) / "extracts"
            build(args.verify_sources, target)
            for name, record in manifest["extracts"].items():
                digest(target / name, record)
        print(f"{len(manifest['upstream'])} originals match, 7 extracts reproduced byte for byte")
        return
    if args.build:
        if not args.into or (args.into.exists() and any(args.into.iterdir())):
            parser.error("--build needs --into with a new or empty directory")
        build(args.build, args.into)
        print(f"built 7 extracts in {args.into}")
        return
    filings = load("grid-filings.json")
    if args.check:
        counts = verify(args.check, load("grid-files.json"))
        data = extract(args.check)
        if args.write:
            (HERE / "grid-inputs.json").write_text(json.dumps(data, indent=1) + "\n")
        elif data != load("grid-inputs.json"):
            raise SystemExit("Private extracts no longer give grid-inputs.json")
        print(f"checked {counts[0]} extracts and {counts[1]} documents")
    result = analyze(load("grid-inputs.json"), filings)
    if args.write:
        (HERE / "grid.json").write_text(json.dumps(result, indent=1) + "\n")
    elif result != load("grid.json"):
        raise SystemExit("grid.json does not match its inputs")
    print(f"{len(result['chain'])} units, {len(result['area_increments'])} load comparisons agree")


if __name__ == "__main__":
    main()
