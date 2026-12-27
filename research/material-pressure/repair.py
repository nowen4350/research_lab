"""Materialize an ephemeral 36-year comparison. Original measurements stay immutable."""

import csv
import math
import re
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import annual_mines
from risk_data import Panel, copper, prices, wdi
from risk_rules import HERE, LEAD_END, digest, sha

from data.evidence import read

ARCHIVE = HERE.parent / "continuity"
BRIDGE = ("unroll.csv", "unmembers.js", "m49.html")
RECORDS = [*(s + ".zip" for s in annual_mines.FILES), *BRIDGE, "panel.csv", "count2025.json"]
CSVS = {
    y: ("whole" if 1998 <= y <= 2002 else "books") + str(y) + ".csv" for y in annual_mines.YEARS
}
REUSED = [*RECORDS, *CSVS.values(), *(f"count{y}.json" for y in CSVS)]


def codes(raw):
    pairs = re.findall(r"<td>([A-Z]{2})</td>\s*<td>([A-Z]{3})</td>", raw)
    result = dict(pairs)
    if len(result) != 248 or result["CG"] != "COG" or result["CD"] != "COD":
        raise ValueError("Check M49 coding")
    return result


def reconcile(row, mapping):
    if row["bgs_statistic_type_trans"] != "Production":
        return "out"
    a, b = row["country_iso2_code"], row["country_iso3_code"]
    if a not in mapping:
        return "outside"
    if mapping[a] == b:
        return "ok"
    if (row["country_trans"], a, b) != ("Congo", "CG", "COD") or mapping[a] != "COG":
        raise ValueError("Unreviewed country mismatch")
    row["country_iso3_code"] = mapping[a]
    return "fixed"


def sources():
    ledger = read(ARCHIVE / "files.json")["documents"]
    return {k: ledger[k]["sha256"] for k in REUSED}


@contextmanager
def repaired(root: Path):
    old = root / "continuity/v1"
    inputs = sources()
    for k, h in inputs.items():
        if sha(old / k) != h:
            raise ValueError(f"Changed prior file {k}")
    mapping = codes((old / "m49.html").read_text())
    status = Counter()
    products = Counter()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        fixed = Path(tmp)
        for name in RECORDS:
            (fixed / name).symlink_to((old / name).resolve())
        for year, name in CSVS.items():
            count = f"count{year}.json"
            (fixed / count).symlink_to((old / count).resolve())
            rows = annual_mines.yearly(old, year)
            edits = 0
            for row in rows:
                change = reconcile(row, mapping)
                status[change] += 1
                if change == "fixed":
                    edits += 1
                    products[row["yearbook_table_trans"]] += 1
            if not edits:
                (fixed / name).symlink_to((old / name).resolve())
                continue
            with (fixed / name).open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        if status["fixed"] != 119 or len(mapping) != len(set(mapping.values())):
            raise ValueError("Changed scope of correction")
        yield (
            fixed,
            {
                "rows": dict(status),
                "stages": dict(sorted(products.items())),
                "inputs": len(inputs),
                "source_digest": digest(inputs),
            },
        )


def rebuild_panel(first, folder, root):
    base = root / "continuity/v1"
    prices_by_year = prices(root / "material-risk/work")
    population = wdi(root / "material-risk/work", "population", "SP.POP.TOTL")
    outputs, gaps, audit = copper(folder)
    original, _, _ = copper(base)
    differences = Counter()
    observed = {}
    for key, x in first.values.items():
        iso, _, y, _ = key
        new = x.copy()
        for stage in ("mine", "refinery"):
            q = outputs.get((y - 3, iso, stage))
            if q != original.get((y - 3, iso, stage)):
                if iso not in ("COD", "COG"):
                    raise ValueError("Unexpected correction")
                differences[stage] += 1
            new[stage] = int(bool(q))
            new[stage + "_kg"] = math.log1p(1000 * float(q or 0) / population[iso, y - 2])
            if q == original.get((y - 3, iso, stage)) and new[stage + "_kg"] != x[stage + "_kg"]:
                raise ValueError("Unintended local change")
        z = new["mine_kg"]
        new["price"] = z * x["Copper"]
        for f, c in (("china_gap", "CHN"), ("usa_gap", "USA")):
            new[f] = z * (gaps[y - 3, c] - gaps[y - 4, c])
        if y <= LEAD_END:
            new["lead_price"] = z * prices_by_year[y + 1]["Copper"]
            new["lead_gap"] = z * (gaps[y + 1, "CHN"] - gaps[y, "CHN"])
        observed[key] = new
    return Panel(
        observed, first.events, {"copper": audit, "changed_local_inputs": dict(differences)}
    )
