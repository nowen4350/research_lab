"""Use comparable marketing years and test the stock assumptions explicitly."""

import json
from collections import Counter
from decimal import Decimal

from soy_annual import trade
from soy_inputs import manifest, verify
from soy_routes import AR, require, tonnes, turnover
from soy_shipping import CHINA, bounds, brazil, dates
from soy_stocks import casde, conab, consecutive, mills, post, psd, warehouses


def source_interval(source, destination, total):
    """Sharp two-way overlap of two margins in a closed pool of fungible tonnes."""
    require(0 <= source <= total and 0 <= destination <= total, "Flow outside pool")
    return max(0, source + destination - total), min(source, destination)


def crop(book, china):
    """Current domestic output into China, if all reported flows share a pool."""
    require(book.opening is not None and china <= book.exports, "Crop allocation")
    return source_interval(book.production, china, book.production + book.opening + book.imports)


def suppliers(folder):
    b = brazil(folder)
    r = json.loads((folder / "seed-2024-01-2025-12.json").read_bytes())
    seed = Counter()
    for x in r["data"]["list"]:
        require(
            x["subHeadingCode"] == "120110"
            and x["year"] in {"2024", "2025"}
            and int(x["metricKG"]) >= 0,
            "Seed scope",
        )
        seed[int(x["year"])] += int(x["metricKG"])
    require(r["success"] and set(seed) == {2024, 2025}, "Seed years")
    br = {y: bounds(b, dates(y))[0] for y in (2017, 2018, 2024, 2025)}

    def quarter(y):
        q = Counter()
        for i in range(1, 4):
            a, _, meta = trade(folder, AR, y * 100 + i)
            require(not meta["estimated"], "Estimated Argentine quarter")
            q.update(a)
        return q

    argentina = []
    for y in (2024, 2025):
        ap = Counter(trade(folder, AR, y)[0])
        ap.subtract(quarter(y))
        require(min(ap.values()) >= 0, "Annual below Q1")
        ap.update(quarter(y + 1))
        argentina.append(ap)
    return br, seed, argentina


def vintages(pair):
    a, b = consecutive(*pair)
    return [list(map(lambda x: None if x is None else round(x), v)) for v in (a, b)]


def compute(folder, arrival):
    verify(folder, manifest("balance"))
    verify(folder, manifest("shipping"))
    ar, br, cn, us = "AR", "BR", "CH", "US"
    books = psd(folder)
    earlier, recent = casde(folder)
    field, chart = post(folder)
    storage = warehouses(folder)
    official = conab(folder)
    shipped, seed, south = suppliers(folder)
    supply = {
        f"{c}{y}": vintages((books[c, y - 1], books[c, y]))
        for c in (br, ar, us, cn)
        for y in (2018, 2025)
    }
    supply.update(
        {
            "CONAB": vintages(official),
            "CASDE18": vintages(earlier),
            "CASDE25": vintages(recent),
            "Post": vintages(field),
        }
    )
    seed_gap = []
    for y, v in zip((2024, 2025), official, strict=True):
        diff = sum(shipped[y].values()) + seed[y] - round(v.exports * 1000)
        require(abs(diff) < 100, "Whole beans vs CONAB")
        seed_gap.append(diff)

    def fresh(a, b, y):
        # Same product within the destination, broad beans on the supply side.
        old, new = [Decimal(shipped[t][CHINA]) / 1000 for t in (y - 1, y)]
        lo1, hi1 = crop(a, old)
        lo2, hi2 = crop(b, new)
        return [
            round(x) for x in (new - old, b.opening + b.imports, lo2, hi2, lo2 - hi1, hi2 - lo1)
        ]

    def change_held(y):
        return storage[f"{y}_2"][1] - storage[f"{y - 1}_2"][1]

    def check_balance(pair):
        # Retain all non-import components. This is a stress, not a new stock estimate.
        return [
            level["total"] + p.production - p.use - p.exports
            for p, level in zip(pair, (arrival["2024_levels"], arrival["2025_levels"]), strict=True)
        ]

    return {
        "unit": "tonnes. Prior then start year. BR Jan, AR Apr, US Sep, China Oct.",
        "columns": [
            "output",
            "imports",
            "total use",
            "crush",
            "exports",
            "balance change",
            "opening",
        ],
        "books": supply,
        "Argentina_Apr_Mar": {
            "net": turnover(*south),
            "export_less_PSD": [
                tonnes(sum(a.values())) - books[ar, y].exports
                for y, a in zip((2024, 2025), south, strict=True)
            ],
        },
        "Brazil": {
            "adding_seed_t": [tonnes(seed[y]) for y in (2024, 2025)],
            "MDIC_both_less_CONAB_kg": seed_gap,
            "crop_columns": [
                "China gain",
                "opening plus imports",
                "crop min",
                "crop max",
                "crop change min",
                "crop change max",
            ],
            "PSD18": fresh(books[br, 2017], books[br, 2018], 2018),
            "PSD25": fresh(books[br, 2024], books[br, 2025], 2025),
            "CONAB25": fresh(*official, 2025),
            "IBGE_respondents_tonnes_half_end": storage,
            "survey_annual_stock_changes": {
                str(y): change_held(y) for y in (2017, 2018, 2024, 2025)
            },
            "survey_change_June_yoy": storage["2025_1"][1] - storage["2024_1"][1],
        },
        "China": {
            "with_receipts": {
                k: check_balance(p)
                for k, p in (
                    ("PSD", (books[cn, 2024], books[cn, 2025])),
                    ("CASDE", recent),
                    ("Post", field),
                )
            },
            "Post_chart_change_Brazil_US": chart,
            "mills_2025_level_yoy": mills(folder),
        },
    }
