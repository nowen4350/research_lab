"""Replicate the hemisphere comparison and stress the same tonnes on both sides."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import duckdb
from openpyxl import load_workbook

from data.evidence import anchors, read

BASE = Path(__file__).parent
PRODUCTS = ("1201", "2601", "2709")


def comtrade(root, file, reporter, flows, codes, total):
    raw = read(root / file)
    rows = {}
    for r in raw["data"]:
        key = r["flowCode"], r["cmdCode"], r["partnerCode"]
        if (
            (r["refYear"], r["reporterCode"], r["partner2Code"]) != (2025, reporter, 0)
            or (r["freqCode"], r["customsCode"], r["motCode"]) != ("A", "C00", 0)
            or key[0] not in flows
            or key[1] not in codes
            or key in rows
        ):
            raise ValueError((file, key))
        rows[key] = r
    if len(rows) != total or raw["count"] != total:
        raise ValueError(f"Partial response {file}")
    return rows


def region(root, partners):
    # Census gives USD millions. Use underlying cell values before rounding to dollars.
    us = {}
    book = load_workbook(root / "country.xlsx", read_only=True, data_only=True)
    try:
        rows = book["country"].values
        header = next(rows)
        if (header[:2], header[15], header[28]) != (("year", "CTY_CODE"), "IYR", "EYR"):
            raise ValueError("Changed Census columns")
        for row in rows:
            if row[0] is None:
                break
            if row[0] == "2025" and row[1] in partners:
                code = partners[row[1]]
                if code in us:
                    raise ValueError(f"Duplicate partner {code}")
                us[code] = {k: round(row[i] * 1e6) for k, i in (("M", 15), ("X", 28))}
    finally:
        book.close()
    if len(us) != 34 or len(partners) != 34:
        raise ValueError("Expected 34 sovereign partners")
    cn = comtrade(root, "cn-market.json", 156, ("X", "M"), ("TOTAL",), 476)
    result = {}
    for omit in (set(), {124, 484}, {124, 484, 76}):
        selected = us.keys() - omit
        result[str(len(selected))] = {
            side: {
                flow: sum(
                    us[code][flow] if side == "US" else int(cn[flow, "TOTAL", code]["primaryValue"])
                    for code in selected
                )
                for flow in "XM"
            }
            for side in ("US", "CN")
        }
    result["china_world"] = sum(int(cn[flow, "TOTAL", 0]["primaryValue"]) for flow in "XM")
    return result


def products(root):
    with (root / "PAIS.csv").open(encoding="latin1") as f:
        ids = {r["CO_PAIS"]: r["CO_PAIS_ISOA3"] for r in csv.DictReader(f, delimiter=";")}
    if (ids["160"], ids["249"]) != ("CHN", "USA"):
        raise ValueError("Destination codes changed")
    with duckdb.connect() as db:
        rows = db.execute(
            """
            SELECT left(CO_NCM, 4) AS hs, count(*), count(distinct CO_MES),
                sum(KG_LIQUIDO::bigint),
                sum(KG_LIQUIDO::bigint) FILTER (CO_PAIS='160'),
                sum(KG_LIQUIDO::bigint) FILTER (CO_PAIS='249')
            FROM read_csv(?, delim=';', all_varchar=true)
            WHERE CO_ANO='2025' AND left(CO_NCM, 4) IN ('1201', '2601', '2709')
            GROUP BY hs ORDER BY hs
            """,
            [str(root / "EXP_2025.csv")],
        ).fetchall()
    china = comtrade(root, "cn-goods.json", 156, ("M",), PRODUCTS, 137)
    brazil = comtrade(root, "br-export.json", 76, ("X",), PRODUCTS, 9)
    table = {}
    for h, count, months, world, east, north in rows:
        if months != 12:
            raise ValueError("Incomplete year")
        other = {k: r for (_, code, k), r in china.items() if code == h and k not in (0, 76)}
        backed = {
            k: r["netWgt"]
            for k, r in other.items()
            if r["netWgt"] is not None and not r["isNetWgtEstimated"]
        }
        if not all(w >= 0 and int(w) == w for w in backed.values()):
            raise ValueError("Expected integral nonnegative kg")
        imports = china["M", h, 76]
        if imports["isNetWgtEstimated"] or not imports["netWgt"]:
            raise ValueError("Missing bilateral weight")
        table[h] = {
            "rows": count,
            "br_world": world,
            "br_cn": east,
            "br_us": north,
            "un_br_cn": int(brazil["X", h, 156]["netWgt"]),
            "cn_br": int(imports["netWgt"]),
            "cn_us": int(backed[842]),
            "other_origins_kg_floor": int(sum(backed.values())),
            "missing": sum(r["netWgt"] is None for r in other.values()),
            "estimated": sum(r["isNetWgtEstimated"] for r in other.values()),
        }
        if h == "1201" and (
            len(other) != len(backed)
            or sum(backed.values()) + imports["netWgt"] != china["M", h, 0]["netWgt"]
        ):
            raise ValueError("Soybean imports fail to reconcile")
    return table


def rebuild(root, ledger):
    folder = root / ledger["version"]
    for name, r in ledger["documents"].items():
        path = folder / name
        with path.open("rb") as f:
            if (
                path.stat().st_size != r["bytes"]
                or hashlib.file_digest(f, "sha256").hexdigest() != r["sha256"]
            ):
                raise ValueError(name)
        if "checks" in r:
            anchors(path, r)
    return {"usd": region(folder, ledger["census_to_comtrade"]), "kg": products(folder)}


def report(data):
    usd, kg = data["usd"], data["kg"]
    print("China less US, USD billion: sales, purchases")
    gaps = []
    for n in ("34", "32", "31"):
        gaps.append([(usd[n]["CN"][f] - usd[n]["US"][f]) / 1e9 for f in "XM"])
        print(n, *(round(x, 3) for x in gaps[-1]))
    if [round(g[1], 1) for g in gaps] != [-788.4, 66.2, -10.2]:
        raise ValueError("Revisit purchase gaps")
    print("CRS share", round(636e9 / usd["china_world"] * 100, 2))
    if set(kg) != set(PRODUCTS) or sum(r["rows"] for r in kg.values()) != 3134:
        raise ValueError("Incomplete screen")
    print("HS, China share %, Mt diverted, extra % of other destinations / origins / ex-US origins")
    for code, r in kg.items():
        base = r["br_cn"]
        a = r["br_world"] - base
        b = r["other_origins_kg_floor"]
        c = b - r["cn_us"]
        if not (b > a > 0 and c > 0 and (a > c) == (code == "1201")):
            raise ValueError("Recheck the ordering")
        if abs(base - r["un_br_cn"]) > 0.001 * base:
            raise ValueError("Brazil export revisions exceed 0.1%")
        print(
            code,
            round(100 * base / r["br_world"], 2),
            round(base / 1e10, 3),
            *(round(10 * base / den, 3) for den in (a, b, c)),
        )
        if code == "1201":
            print("US weight where the comparison ties", round((a - c) / r["cn_us"], 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.save and not args.root:
        parser.error("Need --root when regenerating the aggregate")
    saved = BASE / "buyer-results.json"
    if args.root:
        data = rebuild(args.root, read(BASE / "buyer-inputs.json"))
        if args.save:
            args.save.write_text(json.dumps(data, indent=2) + "\n")
        elif data != read(saved):
            raise ValueError("Rebuild does not match the published aggregates")
    else:
        data = read(saved)
    report(data)
