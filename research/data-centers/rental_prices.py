"""Compare daily OCPI settlements within a GPU model. The public series has no quantities."""

import json
import re
from argparse import ArgumentParser
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from ledger import archive, read, report

MANIFEST = "rental-files.json"
END = date(2026, 12, 22)
MARKETS = ("A100 SXM4", "H100 SXM", "H200", "B200", "B300", "RTX PRO 6000 WS")
SILICON = "silicon-files.json"
DAYS = 30


def cents(series, model):
    """Require exactly three adjacent windows of positive, cent-precision daily values."""
    if series["success"] is not True or series["gpu_type"] != model:
        raise ValueError("Wrong price series")
    dates = [END - timedelta(days=i) for i in reversed(range(3 * DAYS))]
    values = []
    for day, row in zip(dates, series["data"], strict=True):
        stamp = datetime.fromisoformat(row["timestamp"])
        if stamp.tzinfo is None or stamp.astimezone(ZoneInfo("America/New_York")) != (
            datetime.combine(day, time.min, ZoneInfo("America/New_York"))
        ):
            raise ValueError(f"Missing or displaced settlement on {day}")
        amount = Decimal(str(row["index_value"])) * 100
        if not amount.is_finite() or amount <= 0 or int(amount) != amount:
            raise ValueError("Expected positive prices in whole cents")
        values.append(int(amount))
    return values


def change(after, before):
    return round(100 * (after / before - 1), 2)


def compare(values):
    if len(values) != DAYS * 3 or min(values) <= 0:
        raise ValueError("Incomplete, zero or negative prices")
    blocks = [values[i : i + DAYS] for i in range(0, len(values), DAYS)]
    first, prior, latest = map(sum, blocks)
    falls = [sum(values[-width:]) < sum(values[-2 * width : -width]) for width in range(7, 46)]
    return {
        "sum_daily_cents": [first, prior, latest],
        "mean_usd_per_gpu_hour": [round(sum(b) / (100 * DAYS), 4) for b in blocks],
        "mean_change_pct": change(latest, prior),
        "median_change_pct": change(median(blocks[2]), median(blocks[1])),
        "mean_vs_first_pct": change(latest, first),
        "lower_at_widths_7_to_45": sum(falls),
        "equal_gross_constant_hours_change_pct": change(prior, latest),
    }


def example(prior, latest, old_hours=90, limit=100):
    """Same daily cap in both windows. Charge that day's index for each hour sold."""
    if min(prior, latest, limit) <= 0 or not 0 <= old_hours <= limit:
        raise ValueError("Invalid capacity or prices")
    return {
        "old_daily_hours": old_hours,
        "daily_limit": limit,
        "target_cents": old_hours * prior,
        "maximum_cents": limit * latest,
        "previous_occupancy_ceiling_pct": round(100 * latest / prior, 4),
        "can_match": old_hours * prior <= limit * latest,
    }


def ornn(root):
    pages = {name: archive(root, name, MANIFEST).read_text() for name in read(MANIFEST)}
    if "on-demand rentals only" not in pages["ocpi-method.html"]:
        raise ValueError("Recheck index scope")
    description = pages["ocpi-description.md"]
    if "Latest settled values as of December 22, 2026" not in description:
        raise ValueError("Different closing date")
    models = {}
    for model in MARKETS:
        slug = model.removesuffix(" WS").lower().replace(" ", "-")
        data = json.loads(pages["ocpi-" + slug + ".json"], parse_float=Decimal)
        models[model] = cents(data, model)
    return models


def silicon(page, family):
    """Read the visible daily table, ignoring headline percentage badges."""
    (table,) = re.findall(r"<table>(.*?)</table>", page, re.S)
    if family + " rental price trend" not in table or "neo-cloud segment" not in page:
        raise ValueError("Wrong Silicon Data series")
    pairs = re.findall(
        r'<tr><th scope="row">([A-Z][a-z]+ \d{1,2}, 2026)</th><td>(\d+\.\d\d)</td></tr>', table
    )
    dates = [datetime.strptime(k, "%b %d, %Y").date() for k, _ in pairs]
    if dates != [END + timedelta(days=i) for i in range(-28, 2)]:
        raise ValueError("Expected all thirty published dates")
    # Drop 24 November and 23 December to align the last four complete weeks.
    return [int(Decimal(v) * 100) for _, v in pairs[1:-1]]


def fortnight(values):
    if len(values) != 28 or min(values) <= 0:
        raise ValueError("Expected four complete weeks of positive prices")
    weeks = [sum(values[i : i + 7]) for i in range(0, 28, 7)]
    return {
        "weekly_sums_cents": weeks,
        "change_14d_pct": change(sum(weeks[2:]), sum(weeks[:2])),
        "change_7d_pct": change(weeks[3], weeks[2]),
    }


def matched(root):
    other = {name: archive(root, name, SILICON).read_text() for name in read(SILICON)}
    if "basis adjustment" not in other["silicon-methodology.html"]:
        raise ValueError("Recheck basis adjustment")
    common = {}
    for model, values in ornn(root).items():
        if model == "RTX PRO 6000 WS":
            continue
        family = model.split()[0]
        table = other[f"silicon-{family.lower()}.html"]
        common[family] = {
            "ornn": fortnight(values[-28:]),
            "silicon_data": fortnight(silicon(table, family)),
        }
    return {
        "from": (END - timedelta(days=27)).isoformat(),
        "through": END.isoformat(),
        "families": common,
    }


def run(root):
    models = {model: compare(prices) for model, prices in ornn(root).items()}
    return {
        "through": END.isoformat(),
        "days_per_window": DAYS,
        "markets": models,
        "b300_scenario": example(*models["B300"]["sum_daily_cents"][1:]),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--matched", action="store_true")
    args = parser.parse_args()
    if args.matched:
        report(matched(args.root), "rental-comparison.json", args.show)
    else:
        report(run(args.root), "rental-results.json", args.show)
