"""A panel of lagged inputs. A prediction run never requests the target from a row."""

import logging
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from annual_mines import crosswalk, numbers, quantity, records, yearly
from risk_rules import HERE, LEAD_END, PRODUCTS, REGIONS, TEST, Y0, sha

from data.evidence import anchors, read

LEDGER = HERE / "risk-evidence.json"
FILES = ("prio-acd", "nonstate", "onesided")
STAGES = {
    "Mine production of copper": ("mine", "tonnes (metal content)"),
    "Production of refined copper": ("refinery", "tonnes (metric)"),
}
YEARS = range(2001, 2025)
ALIGN = {"VNM": 816, "YEM": 678}


def verify(root):
    ledger = read(LEDGER)
    ref = ledger["reuse"]
    source = read(HERE.parents[1] / ref["manifest"])["documents"]
    old = root / ref["folder"]
    current = root / "material-risk/work"
    checked = 0
    for base, group in (
        (old, {k: source[k] for k in ref["entries"]}),
        (current, ledger["documents"]),
    ):
        for k, meta in group.items():
            path = base / k
            if sha(path) != meta["sha256"]:
                raise ValueError(f"Changed input {k}")
            if meta.get("checks"):
                anchors(path, meta, compact=True)
                checked += len(meta["checks"])
    return (
        old,
        current,
        {"reused": len(ref["entries"]), "new": len(ledger["documents"]), "passages": checked},
    )


def events(old):
    flags = {k: set() for k in ("state", "nonstate", "onesided")}
    size = {}
    for src, key in zip(FILES, flags, strict=True):
        rows, empty = records(old, src)
        if empty or max(int(v["year"]) for v in rows) != 2025:
            raise ValueError(src)
        size[src] = len(rows)
        for v in rows:
            if key == "state" and v["type_of_conflict"] not in ("3", "4"):
                continue
            codes = numbers(v["gwno_loc" if key == "state" else "gwno_location"])
            flags[key].update((code, int(v["year"])) for code in codes)
    flags["main"] = flags["state"] | flags["nonstate"]
    return flags, size


def country_keys(old):
    """One-to-one location mapping throughout all years of the design."""
    panel = crosswalk(old)
    hist = range(1999, 2021)
    stable = {}
    for iso in sorted({k for y, k in panel}):
        vals = {panel.get((year, iso)) for year in hist}
        if len(vals) == 1 and None not in vals:
            stable[iso] = next(iter(vals))
    if stable.keys() & ALIGN.keys():
        raise ValueError("Changed missing mappings")
    stable.update(ALIGN)
    if len(stable) != len(set(stable.values())):
        raise ValueError("Duplicate location")
    return stable


def wdi(folder, name, code):
    meta, rows = read(folder / (name + ".json"))
    if meta["total"] != len(rows) or meta["pages"] != 1 or meta["sourceid"] != "2":
        raise ValueError("Partial World Development Indicators reply")
    amounts = {}
    for r in rows:
        if r["indicator"]["id"] != code:
            raise ValueError(code)
        key = r["countryiso3code"], int(r["date"])
        if len(key[0]) != 3:
            continue
        if key in amounts:
            raise ValueError("Duplicate WDI row")
        amounts[key] = r["value"]
    return amounts


def governance(folder):
    w = openpyxl.load_workbook(folder / "governance.xlsx", read_only=True, data_only=True)
    regions = defaultdict(set)
    data = {}
    for key in ("ge", "cc"):
        rows = w[key].iter_rows(max_col=9, values_only=True)
        header = next(rows)
        if header[8] != "Governance estimate (approx. -2.5 to +2.5)":
            raise ValueError("Expect WGI estimate")
        evidence = {}
        for _, _, iso, region, _, year, dim, n, v in rows:
            if dim != key or not n or (iso, year) in evidence:
                raise ValueError("WGI row")
            if region:
                regions[iso].add(region)
            evidence[iso, year] = v
        data[key] = evidence
    w.close()
    mapping = {iso: REGIONS[next(iter(v))] for iso, v in regions.items() if len(v) == 1}
    return mapping, data


def prices(folder):
    wb = openpyxl.load_workbook(folder / "prices.xlsx", read_only=True, data_only=True)
    rows = list(wb["Annual Prices (Real)"].values)
    wb.close()
    if "real 2010 US dollars" not in rows[1][0]:
        raise ValueError("Price base")
    index = {p: rows[6].index(p) for p in PRODUCTS}
    for p, i in index.items():
        if rows[7][i] != ("($/troy oz)" if p in ("Gold", "Silver") else "($/mt)"):
            raise ValueError("Price unit")
    raw = {s[0]: s for s in rows[8:] if type(s[0]) is int}
    return {
        yr: {k: math.log(raw[yr][i] / raw[yr - 1][i]) for k, i in index.items()}
        for yr in range(2003, 2025)
    }


def copper(old):
    values = defaultdict(list)
    counts = Counter()
    for y in YEARS:
        rows = yearly(old, y)
        counts["rows"] += len(rows)
        for r in rows:
            name = r["yearbook_table_trans"]
            if name not in STAGES:
                continue
            stage, unit = STAGES[name]
            if r["units"] != unit or r["bgs_statistic_type_trans"] != "Production":
                raise ValueError("Wrong product units")
            iso = r["country_iso3_code"]
            if len(iso) != 3:
                raise ValueError("Missing country")
            values[y, iso, stage].append(quantity(r))
    observations = {k: v[0] if len(v) == 1 else None for k, v in values.items()}
    counts["ambiguous"] = sum(len(v) != 1 for v in values.values())
    counts["unknown"] = sum(len(v) == 1 and v[0] is None for v in values.values())
    counts["unique"] = sum(v is not None for v in observations.values())
    totals = {
        y: sum((x or 0) for (t, _, stage), x in observations.items() if stage == "mine" and y == t)
        for y in YEARS
    }
    gaps = {}
    for y in YEARS:
        for iso in ("CHN", "USA"):
            gaps[y, iso] = float(
                (observations[y, iso, "refinery"] - observations[y, iso, "mine"]) / totals[y]
            )
    return observations, gaps, dict(counts)


@dataclass
class Panel:
    values: dict
    events: dict
    audit: dict


def build(root: Path):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    old, folder, verified = verify(root)
    flags, coverage = events(old)
    stable = country_keys(old)
    regions, controls = governance(folder)
    controls["ln_population"] = wdi(folder, "population", "SP.POP.TOTL")
    controls["ln_income"] = wdi(folder, "income", "NY.GDP.PCAP.PP.KD")
    prices_by_year = prices(folder)
    outputs, gaps, mineral = copper(old)
    flow = Counter()
    missing = Counter()
    reported = Counter()
    observations = {}
    for iso, gw in stable.items():
        for y in range(Y0, TEST.stop):
            if y == TEST.start - 1:
                continue
            part = "train" if y < TEST.start else "test"
            flow[f"{part}_start"] += 1
            raw = {k: series.get((iso, y - 2)) for k, series in controls.items()}
            bad = [k for k, x in raw.items() if x is None or (k.startswith("ln_") and x <= 0)]
            if iso not in regions:
                bad.append("region")
            missing.update(part + "_" + k for k in bad)
            if bad:
                continue
            flow[f"{part}_complete"] += 1
            x = {k: math.log(v) if k.startswith("ln_") else v for k, v in raw.items()}
            for k in ("state", "nonstate", "onesided"):
                x[k] = int((gw, y - 2) in flags[k])
                x[k + "5"] = sum((gw, yr) in flags[k] for yr in range(y - 6, y - 1))
            x.update(prices_by_year[y - 2])
            for stage in ("mine", "refinery"):
                key = (y - 3, iso, stage)
                qty = outputs.get(key)
                status = (
                    "absent"
                    if key not in outputs
                    else "unknown"
                    if qty is None
                    else "nil"
                    if not qty
                    else "positive"
                )
                reported[f"{part}_{stage}_{status}"] += 1
                x[stage] = int(status == "positive")
                x[stage + "_kg"] = math.log1p(1000 * float(qty or 0) / raw["ln_population"])
            z = x["mine_kg"]
            x["price"] = z * x["Copper"]
            x["china_gap"] = z * (gaps[y - 3, "CHN"] - gaps[y - 4, "CHN"])
            x["usa_gap"] = z * (gaps[y - 3, "USA"] - gaps[y - 4, "USA"])
            if y <= LEAD_END:
                x["lead_price"] = z * prices_by_year[y + 1]["Copper"]
                x["lead_gap"] = z * (gaps[y + 1, "CHN"] - gaps[y, "CHN"])
            observations[iso, gw, y, regions[iso]] = x
    audit = {
        "evidence": verified,
        "events": coverage,
        "copper": mineral,
        "countries": len(stable),
        "wgi_regions": len(regions),
        "wgi_without_mapping": len(set(regions) - stable.keys()),
        "flow": dict(sorted(flow.items())),
        "loss": dict(sorted(missing.items())),
        "mine_coverage": dict(sorted(reported.items())),
    }
    return Panel(observations, flags, audit)
