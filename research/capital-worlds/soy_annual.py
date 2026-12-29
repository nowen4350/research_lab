"""HS 120190 balances, tariff-line bridges, and observed-destination counterflows."""

import json
import re
from collections import Counter
from decimal import Decimal

from pypdf import PdfReader
from soy_inputs import manifest, verify
from soy_routes import BR, CN, OTHERS, US, delta, receipts, require, swaps, tonnes, turnover

NAMES = {US: "US", BR: "Brazil", 32: "Argentina", 858: "Uruguay", 124: "Canada"}
YELLOW = {"12019011", "12019019"}


def scope(folder):
    for file, anchors in {
        "jul": ("2018年7月6日", "545项", "25%"),
        "mar": ("2025年3月10日", "2025年4月12日", "大豆", "加征10%关税"),
        "april125": ("2025年4月12日", "84%", "125%"),
        "may": ("2025年5月14日", "调整为10%", "暂停实施24%"),
        "nov": ("2025年11月10日", "2025年第2号", "停止实施"),
    }.items():
        page = (folder / f"{file}.html").read_text("gb18030" if file == "jul" else "utf8")
        require(all(term in page for term in anchors), f"Order {file}")

    def annex(file):
        return {
            code
            for page in PdfReader(folder / file).pages
            for code in re.findall(r"\b1201\d{4}\b", page.extract_text())
        }

    require(annex("jul.pdf") == {"12019010", "12019020"}, "2018 soybean items")
    require(annex("mar10.pdf") == YELLOW, "2025 soybean items")
    text = PdfReader(folder / "c12.pdf").pages[2].extract_text()
    require(
        "1201.90.0095 - - - Other t" in text and "1201.10.0000 - - Seed kg" in text, "Schedule B"
    )


def read(path, reporter, period, line=False):
    data = json.loads(path.read_bytes(), parse_float=Decimal)
    rows = data["data"]
    require(not data["error"] and 0 < len(rows) == data["count"] < 500, "Empty or capped result")
    return dimensions(rows, reporter, period, line)


def dimensions(rows, reporter, period, line=False):
    frequency = "A" if period < 10000 else "M"
    for r in rows:
        require(
            r["typeCode"] == "C"
            and r["freqCode"] == frequency
            and int(r["period"]) == period
            and r["reporterCode"] == reporter
            and r["partner2Code"] == r["motCode"] == (-1 if line else 0)
            and r["customsCode"] == ("-1" if line else "C00")
            and (
                r["primaryValue"] > 0
                or (line and reporter == US and r["primaryValue"] == 0 and r["qty"] == 0)
            ),
            "Trade dimensions",
        )
    return rows


def trade(folder, reporter, period, *, imports=None):
    """Require an additive World row. Keep estimated kg, recording their volume."""
    rows = read(folder / f"un-{reporter}-{period}.json", reporter, period)
    flow = "M" if (reporter == CN if imports is None else imports) else "X"
    return reconcile(rows, period, flow)


def reconcile(rows, period, flow):
    year = period if period < 10000 else period // 100
    mass, dollars, estimated = {}, {}, {}
    for r in rows:
        partner = r["partnerCode"]
        require(
            partner >= 0
            and partner not in mass
            and r["cmdCode"] == "120190"
            and r["aggrLevel"] == 6
            and r["isOriginalClassification"]
            and r["flowCode"] == flow
            and r["classificationCode"] in ({"H4", "H5"} if year <= 2019 else {"H6"})
            and r["netWgt"] is not None
            and r["netWgt"] > 0,
            "Unexpected or duplicate partner or mass",
        )
        mass[partner], dollars[partner] = r["netWgt"], r["primaryValue"]
        if r["isNetWgtEstimated"]:
            estimated[partner] = mass[partner]
    require(0 in mass and len(mass) > 1, "Missing World")
    world, value = mass.pop(0), dollars.pop(0)
    gap = sum(mass.values()) - world
    value_gap = sum(dollars.values()) - value
    require(abs(gap) <= Decimal("0.01") and abs(value_gap) <= 1, "World reconciliation")
    stats = {
        "records": len(rows),
        "estimated": len(estimated),
        "world_estimated": 0 in estimated,
        "estimated_kg": sum(v for i, v in estimated.items() if i),
        "gap_g": round(abs(gap) * 1000),
    }
    return mass, dollars, stats


def national(folder, year, weights, dollars):
    """Check Chinese import scope. Partner 840 in tariff lines corresponds to 842 in HS."""
    rows = read(folder / f"cn-national-{year}.json", CN, year, True)
    money, known, selected = Counter(), Counter(), Counter()
    missing = seed = 0
    for r in rows:
        p, k, m = r["partnerCode"], r["cmdCode"], r["netWgt"]
        require(
            p > 0
            and r["flowCode"] == "M"
            and r["classificationCode"] == "H6"
            and r["qtyUnitAbbr"] == "kg"
            and r["qty"] == m
            and m >= 0
            and k in YELLOW | {"12011000", "12019020", "12019030", "12019090"},
            "Chinese tariff item",
        )
        if k == "12011000":
            seed += m
            continue
        if p == 840:
            require(r["partnerISO"] == "USA", "US partner mismatch")
            p = US
        money[p] += r["primaryValue"]
        known[p] += m
        missing += int(m == 0)
        if k in YELLOW:
            selected[p] += m
    require(money == dollars, "Tariff-line values disagree")
    if year >= 2024:
        require(not missing and known == weights and selected[US] == known[US], "Subline mass")
    return selected, {
        "records": len(rows),
        "US_value_USD": round(dollars[US]),
        "unweighed": missing,
        "seed_kg": int(seed),
        "excluded_nonseed_kg": int(sum(known.values()) - sum(selected.values())),
        "short_of_hs_t": tonnes(sum(weights.values()) - sum(known.values())),
    }


def national_us(folder, dollars):
    """Sensitivity only. Schedule B 't' for unlabeled quantities of 1201900095."""
    rows = read(folder / "us-all-2025.json", US, 2025, True)
    usd, kg = Counter(), Counter()
    unidentified = empty = 0
    for r in rows:
        code = r["cmdCode"]
        require(
            code in {"1201900005", "1201900095"}
            and r["flowCode"] in {"DX", "RX", "M"}
            and r["classificationCode"] == "H6",
            "US tariff item",
        )
        if r["flowCode"] == "M":
            continue
        if r["primaryValue"] == 0:
            require(not r["netWgt"] and r["qtyUnitAbbr"] == "kg", "Nonempty dummy")
            empty += 1
            continue
        p = r["partnerCode"]
        # Compare country totals only after the dollar bridge has passed for all 67 partners.
        p = {158: 490, 250: 251, 578: 579}.get(p, p)
        usd[p] += r["primaryValue"]
        unit, q = r["qtyUnitAbbr"], r["qty"]
        require(q is not None and q > 0, "Missing quantity")
        if unit == "kg":
            require(q == r["netWgt"], "US kg")
            kg[p] += q
        else:
            require(code == "1201900095" and unit == "N/A" and not r["netWgt"], "Unexpected unit")
            kg[p] += 1000 * q
            unidentified += q
    require(
        usd == dollars and len(usd) == 67 and empty == 19 and unidentified > 0,
        "US tariff-line totals",
    )
    return dict(kg), int(unidentified)


def circuits(shifts):
    direct = swaps(shifts)
    chain = swaps(shifts, chain=True)
    require(chain >= direct, "Removing paths improved the bound")
    return {"direct": tonnes(direct), "chains": tonnes(chain)}


def compute(folder):
    verify(folder, manifest("annual"))
    scope(folder)
    stats, markets, selected, lines = [], {}, {}, {}
    for year in (2017, 2018, 2023, 2024, 2025):
        for i in (CN,) if year == 2023 else (CN, *NAMES):
            mass, usd, sample = trade(folder, i, year)
            markets[i, year] = mass
            stats.append(sample)
            if i == US and year == 2025:
                estimated = sample["estimated_kg"]
            if i == CN and year >= 2023:
                selected[year], lines[str(year)] = national(folder, year, mass, usd)
            if i == US and year == 2025:
                alternative, unlabeled = national_us(folder, usd)
    episodes = {}
    for y in (2018, 2025):
        m0, m1 = markets[CN, y - 1], markets[CN, y]
        biggest = sorted((i for i in m0 if i != US), key=m0.get, reverse=True)[:4]
        require(set(biggest) == set(OTHERS), "Earlier leading suppliers")
        changes = delta(m0, m1)
        shifts = {i: delta(markets[i, y - 1], markets[i, y]) for i in NAMES}
        ledgers = {}
        for i, name in NAMES.items():
            t = turnover(markets[i, y - 1], markets[i, y])
            t["received_change"] = tonnes(changes[i])
            ledgers[name] = t
        a = {i: v for i, v in shifts.items() if i in (US, BR)}
        episodes[str(y)] = {
            "receipts": receipts(m0, m1),
            "leaders_ppm": round(
                sum(m0[i] for i in OTHERS) * 1000000 / (sum(m0.values()) - m0[US])
            ),
            "exporters": ledgers,
            "swaps": circuits(shifts),
            "brazil_swap": tonnes(swaps(a)),
            "hk_us_change": tonnes(shifts[US].get(CN, 0) + shifts[US].get(344, 0)),
        }
    shifts[US] = delta(markets[US, 2024], alternative)
    return {
        "unit": "tonnes unless labeled",
        "series": len(stats),
        "records": sum(x["records"] for x in stats),
        "estimated_rows": sum(x["estimated"] for x in stats),
        "max_imbalance_g": max(x["gap_g"] for x in stats),
        "china_items": lines,
        "levels_columns": ["US", "Brazil", "Argentina", "total"],
        "China_receipts": {
            str(y): [tonnes(m.get(i, 0)) for i in (US, BR, 32)] + [tonnes(sum(m.values()))]
            for (c, y), m in markets.items()
            if c == CN
        },
        "listed_only": receipts(selected[2024], selected[2025]),
        "estimated_us_2025_ppm": round(estimated * 1000000 / sum(markets[US, 2025].values())),
        "episodes": episodes,
        "us_tonnes_if_missing_unit_t": {
            "unlabeled_qty": unlabeled,
            "flows": turnover(markets[US, 2024], alternative),
            "swaps": circuits(shifts),
        },
        "china_estimated_2023_total": tonnes(sum(markets[CN, 2023].values())),
        "china_2024_vs_estimates": receipts(markets[CN, 2023], markets[CN, 2024]),
    }
