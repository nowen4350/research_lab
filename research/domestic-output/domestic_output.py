"""Compare US trade reversals with BEA output and USGS production. Opens inputs read-only."""

import argparse
import io
import json
import os
import statistics
import sys
import zipfile
from pathlib import Path

import duckdb
import openpyxl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
try:
    from data import marts
    from data.collections import cache, release
    from data.durable import hashes
finally:
    sys.path.pop(0)

INPUTS = {
    "atlas-v1": "9ff61c0987b1063221dfc078e8657d929b3e708ce848af511c5ac21ce12c0f98",
    "minerals-v1": "965d8a646f384255c3956557b7a46f0c7266c3cb08baf6f873bb6a7b7c8f96ea",
    "production-v1": "c7107a05389c3118f24a3f51b49aa8a4234cb65f1a17702074f0e03d1125ede6",
}
YEARS = ("2007", "2012", "2017")
# Our reading of each product's closest BEA parent. Every parent pools other goods.
PARENTS = {
    "284110": "325180",
    "284420": "325180",
    "291736": "325190",
    "570232": "314110",
    "630110": "335210",
    "681019": "327330",
    "691010": "327100",
    "700991": "327200",
    "761410": "33131B",
    "810411": "331410",
    "841810": "335220",
    "850422": "335311",
    "871190": "336991",
    "890520": "336611",
}


def lock(group):
    found = json.loads((ROOT / f"data/collections/{group}.json").read_bytes())
    if release.identity(found) != INPUTS[group]:
        raise ValueError(f"Changed {group} release")
    return found


def opened(root, group, sql):
    db = duckdb.connect()
    marts.attach(db, cache.database(root, lock(group)), "base")
    db.execute((HERE / sql).read_text())
    return db


def records(db, query, params=None):
    cursor = db.execute(query, params or [])
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def trade(db):
    """A reversal needs all six years, not only two window averages."""
    flips = records(
        db,
        """SELECT code, product_name_short AS name, round(early, 3) AS early,
            round(late, 3) AS late, round(late_m) AS imports_m
        FROM products JOIN base.product_hs92 ON product_hs92_code = code
        WHERE complete AND early_max <= .5 AND late_min >= .9 AND late_m >= 100
        ORDER BY late_m DESC, code""",
    )
    totals = records(
        db,
        """SELECT count(*) AS products, count(*) FILTER (complete) AS complete,
            count(*) FILTER (complete AND early <= .5 AND late >= .9 AND late_m >= 100)
                AS average_reversals,
            count(*) FILTER (complete AND early_min >= .9 AND late_min >= .9 AND late_m >= 100)
                AS high_in_all_six_years,
            round(sum(early_m) FILTER (early >= .9) / sum(early_m), 4) AS early_high_import_share,
            round(sum(late_m) FILTER (late >= .9) / sum(late_m), 4) AS late_high_import_share
        FROM products""",
    )[0]
    grid = records(
        db,
        """SELECT cut, floor_m, count(*) FILTER (complete AND early_max <= .5
            AND late_min >= cut AND late_m >= floor_m) AS reversals
        FROM products, (VALUES (.8), (.9), (.95)) a(cut), (VALUES (10), (100), (1000)) b(floor_m)
        GROUP BY ALL ORDER BY ALL""",
    )
    return {
        **totals,
        "reversals": flips,
        "thresholds": [{**g, "cut": float(g["cut"])} for g in grid],
    }


def sheet(rows, wanted):
    """Read named columns for manufactured commodities, leaving blanks as None."""
    header = next(i for i, r in enumerate(rows) if r[0] == "Code")
    names = [str(c).strip() for c in rows[header]]
    at = {w: names.index(w) for w in wanted}
    return {
        str(r[0]): {"name": r[1], **{w: r[i] for w, i in at.items()}}
        for r in rows[header + 1 :]
        if r[0] and str(r[0])[0] == "3" and len(str(r[0])) == 6
    }


def balance(output, imports, exports):
    """Return import shares of supply, two-way trade and apparent use, or None if unknown."""
    supply = trade_share = use = None
    if output is not None and imports is not None and output + imports > 0:
        supply = imports / (output + imports)
    if imports is not None and exports is not None and imports + exports > 0:
        trade_share = imports / (imports + exports)
    # Exports above output imply re-exports or margins, so the usual ratio exceeds one.
    if None not in (output, imports, exports) and exports <= output and output + imports > exports:
        use = imports / (output + imports - exports)
    return {"supply": supply, "trade": trade_share, "use": use}


def benchmark(root):
    source = lock("production-v1")["sources"]["bea"]
    data = (root / f"{source['sha256']}.zip").read_bytes()
    if hashes(data)["sha256"] != source["sha256"]:
        raise ValueError("Changed BEA archive")
    books = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for key, member in (
            ("supply", "Supply_2017_DET.xlsx"),
            ("use", "Use_SUT_Framework_2017_DET.xlsx"),
        ):
            book = openpyxl.load_workbook(
                io.BytesIO(archive.read(member)), read_only=True, data_only=True
            )
            wanted = ("T007", "MCIF", "T013") if key == "supply" else ("F04000",)
            books[key] = {y: sheet(list(book[y].values), wanted) for y in YEARS}
            book.close()
    if len({frozenset(b[y]) for b in books.values() for y in YEARS}) != 1:
        raise ValueError("BEA commodity codes differ between tables or years")
    result = {}
    for code, row in books["supply"]["2017"].items():
        result[code] = {"name": row["name"]}
        for y in YEARS:
            s, x = books["supply"][y][code], books["use"][y][code]["F04000"]
            q, m = s["T007"], s["MCIF"]
            if None not in (q, m, s["T013"]) and abs(q + m - s["T013"]) > 2:
                raise ValueError(f"BEA supply does not add up for {code} in {y}")
            result[code][y] = {"output": q, "imports": m, "exports": x, **balance(q, m, x)}
    return result


def rounded(value):
    return None if value is None else round(value, 3)


def output(bea):
    end = {code: row["2017"] for code, row in bea.items()}
    high_trade = [r for r in end.values() if r["trade"] is not None and r["trade"] >= 0.9]
    listed = sorted(
        (c for c, r in end.items() if r["supply"] is not None and r["supply"] >= 0.75),
        key=lambda c: (-end[c]["supply"], c),
    )
    return {
        "commodities": len(bea),
        "output": {
            y: {
                "positive": sum((r[y]["output"] or 0) > 0 for r in bea.values()),
                "zero": sum(r[y]["output"] == 0 for r in bea.values()),
                "blank": sum(r[y]["output"] is None for r in bea.values()),
                "imports_majority_of_supply": sum(
                    (r[y]["supply"] or 0) > 0.5 for r in bea.values()
                ),
            }
            for y in YEARS
        },
        "supply_unknown_2017": sum(r["supply"] is None for r in end.values()),
        "use_unknown_2017": sum(r["use"] is None for r in end.values()),
        "import_heavy_trade_2017": {
            "commodities": len(high_trade),
            "positive_output": sum((r["output"] or 0) > 0 for r in high_trade),
            "median_output_m": statistics.median(r["output"] for r in high_trade),
            "median_supply_share": rounded(statistics.median(r["supply"] for r in high_trade)),
        },
        "highest_supply_shares": [
            {
                "code": c,
                "name": bea[c]["name"],
                "output_m": [bea[c][y]["output"] for y in YEARS],
                "import_supply_share": [rounded(bea[c][y]["supply"]) for y in YEARS],
            }
            for c in listed
        ],
    }


def parents(flips, bea):
    if {f["code"] for f in flips} != PARENTS.keys():
        raise ValueError("Review the BEA parents for the changed reversal list")
    return [
        {
            "product": f["code"],
            "parent": PARENTS[f["code"]],
            "name": bea[PARENTS[f["code"]]]["name"],
            "parent_output_2017_m": bea[PARENTS[f["code"]]]["2017"]["output"],
            "parent_import_supply_share_2017": rounded(bea[PARENTS[f["code"]]]["2017"]["supply"]),
        }
        for f in flips
    ]


def minerals(db):
    if db.execute("SELECT count(*) FROM series WHERE n<>periods").fetchone()[0]:
        raise ValueError("Several USGS values share one series and period")
    counts = records(
        db,
        """SELECT count(*) AS series, count(DISTINCT chapter) AS chapters,
            count(*) FILTER (periods = 5) AS five_years,
            count(*) FILTER (periods = 5 AND list_unique(states) = 1 AND states[1] = 'zero')
                AS zero_all_years,
            count(*) FILTER (states[-1] = 'zero') AS zero_latest,
            count(*) FILTER (states[-1] = 'positive') AS positive_latest,
            count(*) FILTER (states[-1] = 'withheld') AS withheld_latest,
            count(*) FILTER (states[-1] = 'unknown') AS unknown_latest
        FROM series""",
    )[0]
    zeros = records(
        db,
        """SELECT chapter, commodity AS commodity, detail,
            array_to_string(states, ', ') AS states FROM series
        WHERE list_contains(states, 'zero') ORDER BY ALL""",
    )
    return {**counts, "series_with_zero": zeros}


def build(root):
    with opened(root, "atlas-v1", "trade.sql") as db:
        goods = trade(db)
    bea = benchmark(root)
    with opened(root, "minerals-v1", "minerals.sql") as db:
        direct = minerals(db)
    return {
        "inputs": INPUTS,
        "trade": goods,
        "output": output(bea),
        "parents": parents(goods["reversals"], bea),
        "minerals": direct,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=os.environ.get("ATLAS_COLLECTIONS"))
    parser.add_argument("--check", action="store_true", help="compare with result.json")
    args = parser.parse_args()
    found = build(ROOT / (args.root or ".local/collections"))
    text = json.dumps(found, indent=2, ensure_ascii=False) + "\n"
    if not args.check:
        print(text, end="")
        return
    if text != (HERE / "result.json").read_text():
        raise SystemExit("Results differ from result.json")
    print(
        f"Matched {found['trade']['complete']} products, {found['output']['commodities']} BEA "
        f"commodities and {found['minerals']['series']} USGS series"
    )


if __name__ == "__main__":
    main()
