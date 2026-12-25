"""Country-year indicators and annual mine quantities. Publish only aggregated comparisons."""

import csv
import io
from collections import Counter, defaultdict
from decimal import Decimal
from zipfile import ZipFile

from data.evidence import read

YEARS = range(1989, 2025)
FILES = ("actor", "prio-acd", "dyadic", "onesided", "nonstate")
NIL = "Nil (nothing produced)"


def numbers(value):
    return {int(i.strip()) for i in value.split(",")}


def records(root, key):
    with ZipFile(root / (key + ".zip")) as archive:
        (member,) = archive.namelist()
        text = archive.read(member).decode("latin-1" if key == "actor" else "utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    clean = [r for r in rows if any(r.values())]
    if not clean or any(r.get("Version", r.get("version")) != "26.1" for r in clean):
        raise ValueError(f"Expected UCDP version 26.1 in {key}")
    return clean, len(rows) - len(clean)


def conflicts(root):
    tables = {}
    counts = {}
    for key in FILES:
        rows, blank = records(root, key)
        tables[key] = rows
        counts[key] = {"observations": len(rows), "blank": blank}
        if key != "actor":
            years = [int(r["year"]) for r in rows]
            counts[key].update(
                first=min(years), last=max(years), last_count=years.count(max(years))
            )
    actors = {int(r["ActorId"]): int(r["Org"]) for r in tables["actor"]}
    if len(actors) != len(tables["actor"]) or set(actors.values()) != {1, 2, 3, 4}:
        raise ValueError("Actor schema or uniqueness changed")
    roles = defaultdict(set)
    coalitions = set()
    coalition_sides = 0
    flags = defaultdict(set)
    for key in FILES[1:]:
        for row in tables[key]:
            year = int(row["year"])
            loc = numbers(row.get("gwno_loc", row.get("gwno_location")))
            if key == "prio-acd":
                if row["type_of_conflict"] in ("3", "4"):
                    flags["internal"].update((year, c) for c in loc)
                flags["state"].update((year, c) for c in loc)
                continue
            if key == "onesided":
                sides = [(row["actor_id"], row["coalition_components"])]
            else:
                sides = [
                    (row[f"side_{side}_id"], row.get(f"side_{side}_components")) for side in "ab"
                ]
            ids = set()
            for side_id, members in sides:
                side = numbers(side_id)
                if members:
                    if side & actors.keys():
                        raise ValueError("Coalition and actor namespaces overlap")
                    coalition_sides += 1
                    coalitions |= side
                    side = numbers(members)
                if side - actors.keys():
                    raise ValueError("An actor is missing after splitting coalitions")
                ids |= side
            if key == "dyadic" and row["type_of_conflict"] in ("3", "4"):
                roles["internal side B"] |= numbers(row["side_b_id"])
                if year == 2025:
                    roles["internal side B 2025"] |= numbers(row["side_b_id"])
            roles[key] |= ids
            roles["union"] |= ids
            if year == 2025:
                roles["2025"] |= ids
            if key == "dyadic":
                continue
            flags[key].update((year, c) for c in loc)
            if key == "nonstate" and row["org"] == "1":
                flags["organized"].update((year, c) for c in loc)
    roles["actor roster"] = set(actors)
    by_role = {
        label: dict(sorted(Counter(str(actors.get(i, "unmatched")) for i in ids).items()))
        for label, ids in roles.items()
    }
    flags["any"] = flags["state"] | flags["onesided"] | flags["nonstate"]
    counts["coalitions"] = {"distinct": len(coalitions), "sides": coalition_sides}
    counts["roles"] = by_role
    return counts, flags


def crosswalk(root):
    candidates = defaultdict(set)
    with (root / "panel.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["iso3c"] and row["gwn"].isdecimal():
                candidates[int(row["year"]), row["iso3c"]].add(int(row["gwn"]))
    if max(year for year, _ in candidates) != 2020:
        raise ValueError("Check end of countrycode coverage")
    return {k: next(iter(v)) for k, v in candidates.items() if len(v) == 1}


def quantity(r):
    raw = r["quantity"]
    val = Decimal(raw) if raw else None
    if val is not None and val > 0:
        return val
    if val == 0 and r["data_precision_description"] == NIL:
        return Decimal(0)
    return None


def yearly(root, year):
    prefix = "whole" if 1998 <= year <= 2002 else "books"
    with (root / f"{prefix}{year}.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    expected = read(root / f"count{year}.json")["numberMatched"]
    if not rows or len(rows) != expected or len({r["synthetic_id"] for r in rows}) != expected:
        raise ValueError(f"Incomplete annual response for {year}")
    if any(int(r["year"][:4]) != year for r in rows):
        raise ValueError("Wrong year")
    return rows


OTHER = {
    "fuels": {"crude petroleum", "natural gas"},
    "ores": {"bauxite", "chromium ores and concentrates", "iron ore", "manganese ore"},
}


def mines(root, domain="metals", align=False):
    if read(root / "count2025.json")["numberMatched"] != 0:
        raise ValueError("The frozen extraction must end in 2024")
    codes = crosswalk(root)
    if align:
        for iso, code, start in (("VNM", 816, 1989), ("YEM", 678, 1991), ("SRB", 345, 2007)):
            codes.update({(t, iso): code for t in range(start, 2021)})
    counts = Counter()
    observations = defaultdict(list)
    families = set()
    for year in YEARS:
        rows = yearly(root, year)
        counts["all rows"] += len(rows)
        for r in rows:
            if r["bgs_statistic_type_trans"] != "Production":
                continue
            counts["production"] += 1
            title = r["yearbook_table_trans"]
            prefix = "Mine production of " if domain == "metals" else "Production of "
            if not title.startswith(prefix):
                continue
            name = title.removeprefix(prefix)
            if domain != "metals" and name not in OTHER[domain]:
                continue
            counts["mine rows"] += 1
            if name == "platinum group metals":
                counts["group excluded"] += 1
                continue
            iso = r["country_iso3_code"]
            gw = codes.get((min(year, 2020), iso))
            if not gw:
                counts["no mapping"] += 1
                continue
            key = (iso, gw, r["yearbook_table_id"], r["bgs_commodity_code"], r["units"])
            families.add(name)
            observations[key, year].append(quantity(r))
    if domain != "metals" and families != OTHER[domain]:
        raise ValueError("Incomplete product set")
    panel = defaultdict(dict)
    for (key, year), values in observations.items():
        if len(values) != 1:
            counts["ambiguous rows"] += len(values)
        elif values[0] is None:
            counts["unknown"] += 1
        else:
            panel[key][year] = values[0]
            counts["positive" if values[0] else "explicit nil"] += 1
    return panel, {**counts, "series": len(panel), "families": sorted(families)}


def risk_set(panel):
    """Keep unmatched targets in the attrition analysis, including the last year."""
    for (iso, gw, table, _commodity, _unit), years in panel.items():
        for year in range(1991, 2025):
            old = years.get(year - 2)
            prev = years.get(year - 1)
            qty = years.get(year)
            if not old or not prev:
                continue
            yield iso, gw, table, year, 5 * prev <= 4 * old, qty, prev
