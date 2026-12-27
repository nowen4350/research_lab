"""Trace one 2025 US person-day of flour disappearance to gross wheat and area."""

import argparse
import hashlib
import json
from contextlib import closing
from math import fsum, isclose
from pathlib import Path

from openpyxl import load_workbook

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
RECORD = HERE / "workerfood.json"
LEDGER = HERE / "workerfood-files.json"
LB_PER_CWT, LB_PER_BU, OZ_PER_LB, FT2_PER_ACRE = 100, 60, 16, 43560


def require(ok, message):
    if not ok:
        raise ValueError(message)


def calendar_2025(rows):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    expected = list(zip(["2024/25"] * 5 + ["2025/26"] * 7, months, strict=True))
    require([row[:2] for row in rows] == expected, "Need January–December 2025 in order")
    for _, month, ground, imports, other, exports, food in rows:
        require(isclose(ground + imports + other - exports, food), f"{month} food balance")
    columns = zip(*(row[2:] for row in rows), strict=True)
    keys = ["ground", "imports", "nonmilled", "exports", "food"]
    totals = {k: round(fsum(col), 9) for k, col in zip(keys, columns, strict=True)}
    return {"months": len(rows), **totals}


def extract(root, ledger):
    folder = root / ledger["directory"]
    docs = ledger["documents"]
    require(set(docs) == {"wheat.xlsx", "ers.html", "nist.pdf"}, "Source inventory")
    for name, spec in docs.items():
        path = folder / name
        require(path.stat().st_size == spec["bytes"], name)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == spec["sha256"], name)
        if name != "wheat.xlsx":
            anchors(path, spec)

    with closing(load_workbook(folder / "wheat.xlsx", read_only=True, data_only=True)) as book:
        require(book["Contents"]["A50"].value == "Updated: December 10, 2026", "Edition")
        year, output, imports, supply, flour, products, domestic, people, per_capita = (
            cell.value for cell in book["Table29"][39]
        )
        mill_year, ground, extraction, milled, feed = (cell.value for cell in book["Table28"][40])
        crop, season, _, acres, bushels, yield_bu, _ = (cell.value for cell in book["Table01"][162])
        require(year == mill_year == "2025", "Calendar years")
        require((crop, season) == ("All wheat", "2025/26"), "Harvest")
        monthly = list(book["Table14"].iter_rows(min_row=430, max_row=441, values_only=True))
    return {
        "Table29": dict(
            output_kcwt=output,
            imports_kcwt=imports,
            supply_kcwt=supply,
            flour_exports_kcwt=flour,
            product_exports_kcwt=products,
            domestic_kcwt=domestic,
            population_thousands=people,
            lb_per_person=per_capita,
        ),
        "Table28": dict(
            ground_kbu=ground, extraction_pct=extraction, output_kcwt=milled, millfeed_ktons=feed
        ),
        "Table14": calendar_2025(monthly),
        "Table01": dict(harvested_million_acres=acres, million_bu=bushels, bu_per_acre=yield_bu),
    }


def quantities(flour_lb, wheat_bu, yield_bu):
    """US harvested area equivalent of gross grain, with no credit for millfeed."""
    acres = wheat_bu / yield_bu
    return dict(
        flour_lb=round(flour_lb, 12),
        flour_oz=round(flour_lb * OZ_PER_LB, 12),
        wheat_bu=round(wheat_bu, 12),
        wheat_lb=round(wheat_bu * LB_PER_BU, 12),
        wheat_oz=round(wheat_bu * LB_PER_BU * OZ_PER_LB, 12),
        harvested_acres_equivalent=round(acres, 12),
        harvested_ft2_equivalent=round(acres * FT2_PER_ACRE, 12),
    )


def report(inputs):
    supply, mill, grain, crop = (inputs[k] for k in ("Table29", "Table28", "Table14", "Table01"))
    people = supply["population_thousands"]
    yield_bu = crop["bu_per_acre"]
    require(people > 0 and yield_bu > 0 and crop["harvested_million_acres"] > 0, "Denominators")
    require(
        round(crop["million_bu"] / crop["harvested_million_acres"], 4) == yield_bu,
        "Yield per harvested acre",
    )
    exports = supply["flour_exports_kcwt"] + supply["product_exports_kcwt"]
    flour = supply["domestic_kcwt"] * LB_PER_CWT / people
    require(
        isclose(supply["output_kcwt"] + supply["imports_kcwt"], supply["supply_kcwt"])
        and isclose(supply["supply_kcwt"] - exports, supply["domestic_kcwt"])
        and isclose(flour, supply["lb_per_person"]),
        "Disappearance or population",
    )
    net = grain["food"] - grain["nonmilled"]
    require(
        grain["months"] == 12
        and net > 0
        and isclose(net, grain["ground"] + grain["imports"] - grain["exports"]),
        "Milled food balance",
    )
    require(
        grain["ground"] == mill["ground_kbu"] > 0
        and mill["output_kcwt"] == supply["output_kcwt"] > 0,
        "Milling totals",
    )
    mill_bu_per_lb = mill["ground_kbu"] / (mill["output_kcwt"] * LB_PER_CWT)
    require(isclose(100 / (LB_PER_BU * mill_bu_per_lb), mill["extraction_pct"]), "Extraction")
    shortcut = supply["domestic_kcwt"] * LB_PER_CWT * mill_bu_per_lb

    def share(divisor):
        return quantities(flour / divisor, net / people / divisor, yield_bu)

    return dict(
        sources=dict(
            ledger="workerfood-files.json",
            input_sheets="wheat.xlsx",
            population_and_wheat_units="ers.html",
            customary_units="nist.pdf",
        ),
        scope="2025 US residents plus Armed Forces overseas, all ages, no occupation filter.",
        units="k = thousand. Table14 amounts in thousand grain-equivalent bushels.",
        conversions=dict(
            lb_per_cwt=LB_PER_CWT,
            wheat_lb_per_bu=LB_PER_BU,
            oz_per_lb=OZ_PER_LB,
            ft2_per_acre=FT2_PER_ACRE,
        ),
        inputs=inputs,
        grain_check=dict(
            trade_adjusted_kbu=net,
            uniform_mill_ratio_kbu=round(shortcut, 9),
            shortcut_error_pct=round(100 * (shortcut / net - 1), 6),
        ),
        basis=(
            "Disappearance includes some traded products at product weight. Use Table14 grain "
            "equivalents less nonmilled use, no millfeed credit and 2025/26 US yield."
        ),
        person_year=share(1),
        person_day=share(365),
        allocation_only=dict(work_hour_of_8=share(365 * 8), work_hour_of_7=share(365 * 7)),
        one_coding_hour_saved=dict(
            actual_incremental_kcal=None,
            observed_food_change=None,
            fixed_meals_waste_and_restocks_delta=quantities(0, 0, yield_bu),
            spending_change_alone_delta=None,
            caveat=(
                "Null means unidentified. Leisure or reassignment can leave orders unchanged. "
                "Calorie differences depend on the replacement activity."
            ),
        ),
        separate_mill_scenario=dict(
            condition="One additional pound of output at the US mill mix, independent of hours.",
            quantity_delta=quantities(1, mill_bu_per_lb, yield_bu),
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="verify archived inputs under workerfood/v1")
    parser.add_argument("--save", action="store_true", help="rebuild the public record from --root")
    args = parser.parse_args()
    if args.save and not args.root:
        parser.error("--save requires --root")
    data = extract(args.root, read(LEDGER)) if args.root else read(RECORD)["inputs"]
    out = report(data)
    if args.save:
        RECORD.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    else:
        require(out == read(RECORD), "workerfood.json changed")
    print("3 archived files verified" if args.root else "Public aggregates verified")
    print("4 USDA tables, 12 months, 1 person-day", out["person_day"])


if __name__ == "__main__":
    main()
