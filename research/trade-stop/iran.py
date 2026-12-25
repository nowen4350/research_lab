"""Account for world oil through the 2026 Hormuz disruption in barrels.

Run `python research/trade-stop/iran.py INPUT_DIR` to rebuild `iran.json` offline.
Flows are million barrels per day. Stocks are million barrels.
"""

import argparse
import calendar
import csv
import hashlib
import html
import io
import json
import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).parent
GULF = {
    "papr_ir": "Iran",
    "papr_iz": "Iraq",
    "papr_ku": "Kuwait",
    "papr_sa": "Saudi Arabia",
    "papr_ba": "Bahrain",
    "papr_qa": "Qatar",
    "papr_tc": "United Arab Emirates",
}
TABLES = ("3atab", "3btab", "3ctab", "3dtab", "3etab", "4atab")
SHOCK = [(2026, m) for m in range(3, 12)]
PREWAR = [(2025, 12), (2026, 1), (2026, 2)]
QUARTERS = {"2Q26": [4, 5, 6], "3Q26": [7, 8, 9]}
LNG = "LNG flows through the Strait of Hormuz (billion cubic feet per day)"
PHASES = {
    "March": [3],
    "April to June": [4, 5, 6],
    "July to September": [7, 8, 9],
    "October to November": [10, 11],
}
VINTAGES = ("mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov")


def days(month):
    return calendar.monthrange(*month)[1]


def previous(month):
    year, number = month
    return (year, number - 1) if number > 1 else (year - 1, 12)


def mean(series, months):
    """Average a daily flow over calendar months."""
    return sum(series[m] * days(m) for m in months) / sum(map(days, months))


def total(series, months):
    """Convert a daily flow into barrels."""
    return sum(series[m] * days(m) for m in months)


def read_steo(path, tables=TABLES):
    """Read every monthly series, keyed by lower-case EIA identifier."""
    book = load_workbook(path, read_only=True, data_only=True)
    out = {}
    for name in tables:
        rows = list(book[name].iter_rows(values_only=True))
        starts = [(i, y) for i, y in enumerate(rows[2]) if i > 1 and isinstance(y, int)]
        columns = {(y, m): i + m - 1 for i, y in starts for m in range(1, 13)}
        for row in rows[4:]:
            if not isinstance(row[0], str) or row[0].lower() in out:
                continue
            values = {
                k: row[c]
                for k, c in columns.items()
                if c < len(row) and isinstance(row[c], int | float)
            }
            if values:
                out[row[0].lower()] = values
    book.close()
    return out


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.cell = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.rows:
            self.rows[-1].append(" ".join("".join(self.cell).split()))
            self.cell = None


def read_security(path):
    """Read quarterly strategic stocks and Hormuz flows from the EIA page."""
    parser = Tables()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    stocks, flows, header = {}, {}, []
    for row in parser.rows:
        quarters = [c for c in row if re.fullmatch(r"[1-4]Q\d\d", c)]
        if quarters:
            header = quarters
            continue
        if len(row) != len(header) + 1 or not header:
            continue
        try:
            values = [float(c.replace(",", "")) for c in row[1:]]
        except ValueError:
            continue
        (stocks if len(header) == 4 else flows).setdefault(
            row[0], dict(zip(header, values, strict=True))
        )
    return stocks, flows


def read_jodi(primary, secondary, places=("CN", "JP", "KR", "KW", "SA")):
    """Read reported flows in mb/d and closing stocks in mb for the checks."""
    wanted = {"INDPROD", "TOTIMPSB", "TOTEXPSB", "REFINOBS", "TOTDEMO"}
    units = {",KBD,", ",CLOSTLV,KBBL,"}
    products = {"CRUDEOIL", "TOTCRUDE", "TOTPRODS"}
    prefixes = tuple(f"{p},{y}-" for p in places for y in (2025, 2026))
    out = {}
    for path in (primary, secondary):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                with archive.open(name) as raw:
                    lines = io.TextIOWrapper(raw, encoding="utf-8")
                    chosen = (
                        x for x in lines if x.startswith(prefixes) and any(u in x for u in units)
                    )
                    for place, period, product, flow, _, value, _ in csv.reader(chosen):
                        if product not in products or flow not in wanted | {"CLOSTLV"}:
                            continue
                        try:
                            number = float(value) / 1000
                        except ValueError:
                            continue
                        month = tuple(map(int, period.split("-")))
                        out.setdefault((place, product, flow), {})[month] = number
    return out


def plain(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"(?s)<(script|style).*?</\1>", " ", text)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def read_claims(sources, directory):
    """Accept a transcribed number only when its sentence is in the saved page."""
    pages, out = {}, {}
    for name, claim in sources["claims"].items():
        page = pages.setdefault(claim["file"], plain(directory / claim["file"]))
        start = claim["offset"]
        snippet = page[start : start + claim["characters"]]
        digest = hashlib.sha256(snippet.encode()).hexdigest()
        if digest != claim["sha256"] or str(claim["value"]).lstrip("-") not in snippet:
            raise ValueError(f"Claim text or magnitude changed for {name}")
        out[name] = claim["value"]
    return out


def verify(sources, directory):
    for item in sources["files"]:
        digest = hashlib.sha256((directory / item["file"]).read_bytes()).hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"input changed: {item['file']}")


def expected(old, new, months, method="rebased"):
    """Estimate the no-disruption path on the current statistical definition.

    `rebased` adds the growth forecast before the war to the revised 2025 level.
    `year_ago` repeats 2025. `flat` holds the last three months before the war.
    """
    if method == "rebased":
        return {(y, m): new[2025, m] + old[y, m] - old[2025, m] for y, m in months}
    if method == "year_ago":
        return {(y, m): new[2025, m] for y, m in months}
    if method == "flat":
        return dict.fromkeys(months, mean(new, PREWAR))
    raise ValueError(method)


def bridge(plan_supply, supply, plan_demand, demand, gulf_loss):
    """Close one month.

    Gulf loss - change elsewhere = supply gap = lower use + stock swing.
    The stock swing is a planned build that never happened plus an actual draw.
    """
    gap = plan_supply - supply
    lower_use = plan_demand - demand
    planned_build = plan_supply - plan_demand
    draw = demand - supply
    return {
        "gulf_loss": gulf_loss,
        "elsewhere": gulf_loss - gap,
        "supply_gap": gap,
        "lower_use": lower_use,
        "planned_build": planned_build,
        "actual_draw": draw,
        "closure": gap - lower_use - planned_build - draw,
    }


def draws(steo, months):
    """Split the reported draw into counted stocks and EIA's balancing item."""
    out = {}
    for m in months:
        before, n = previous(m), days(m)
        us = (steo["pasxpus"][before] - steo["pasxpus"][m]) / n
        reserve = (steo["cosqpus"][before] - steo["cosqpus"][m]) / n
        other = (steo["pasc_ooecd_t3"][before] - steo["pasc_ooecd_t3"][m]) / n
        whole = steo["patc_world"][m] - steo["papr_world"][m]
        out[m] = {
            "us_commercial": us,
            "us_reserve": reserve,
            "other_oecd_commercial": other,
            "balancing_item": whole - us - reserve - other,
            "total": whole,
        }
    return out


def gulf(steo):
    months = set.intersection(*(set(steo[k]) for k in GULF))
    return {m: sum(steo[k][m] for k in GULF) for m in months}


def rounded(value, places=3):
    if isinstance(value, dict):
        return {k: rounded(v, places) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v, places) for v in value]
    return round(value, places) + 0.0 if isinstance(value, float) else value


def accounting(old, new, method="rebased", months=SHOCK):
    supply = expected(old["papr_world"], new["papr_world"], months, method)
    demand = expected(old["patc_world"], new["patc_world"], months, method)
    output = gulf(new)
    base = mean(output, PREWAR)
    return {
        m: bridge(
            supply[m], new["papr_world"][m], demand[m], new["patc_world"][m], base - output[m]
        )
        for m in months
    }


def summary(rows, months):
    keys = next(iter(rows.values())).keys()
    return {k: mean({m: rows[m][k] for m in months}, months) for k in keys}


def outsiders(old, new, monthly):
    """Keep every forecast country producer outside the seven, excluding group rows."""
    names = sorted(
        k
        for k in old
        if re.fullmatch("papr_[a-z]{2}", k)
        and k not in GULF
        and k in new
        and all(m in old[k] and m in new[k] for m in SHOCK)
    )
    if not names:
        raise ValueError("Missing named producers")
    contributions = {}
    for name in names:
        forecast = expected(old[name], new[name], SHOCK)
        contributions[name] = mean(new[name], SHOCK) - mean(forecast, SHOCK)
    net = sum(contributions.values())
    gap = mean({m: monthly[m]["elsewhere"] for m in SHOCK}, SHOCK)
    return {
        "country_deltas": contributions,
        "net": net,
        "above": sum(max(v, 0) for v in contributions.values()),
        "below": sum(min(v, 0) for v in contributions.values()),
        "unallocated": gap - net,
        "missing_group_forecasts": [k for k in GULF if not all(m in old[k] for m in SHOCK)],
    }


def build(directory, sources=None, check=True):
    directory = Path(directory)
    sources = sources or json.loads((HERE / "iran-inputs.json").read_text())
    if check:
        verify(sources, directory)
    old = read_steo(directory / "iran-steo-feb26.xlsx")
    new = read_steo(directory / "iran-steo-dec26.xlsx")
    stocks, flows = read_security(directory / "iran-steo-energysecurity.html")
    jodi = read_jodi(directory / "iran-jodi-primary.zip", directory / "iran-jodi-secondary.zip")
    claims = read_claims(sources, directory)
    rows, counted = accounting(old, new), draws(new, SHOCK)
    output = gulf(new)
    base = mean(output, PREWAR)
    trough = min(SHOCK, key=output.get)

    us_plan = expected(old["papr_us"], new["papr_us"], SHOCK)
    us_gain = {m: new["papr_us"][m] - us_plan[m] for m in SHOCK}
    outside = {m: new["papr_world"][m] - output[m] for m in output}

    # Six months with quarter-end government stocks on both sides.
    half = [(2026, m) for q in QUARTERS.values() for m in q]
    government = {k: stocks[k]["1Q26"] - stocks[k]["3Q26"] for k in stocks if k != "United States"}
    half_draw = {k: total({m: counted[m][k] for m in half}, half) for k in counted[half[0]]}
    named = sum(government.values())

    draw_total = total({m: counted[m]["total"] for m in SHOCK}, SHOCK)
    observed = claims["iea_cumulative_october"] + claims["iea_november_draw"]
    through = {
        f"2026-{end:02d}": total(
            {m: counted[m]["total"] for m in SHOCK}, [m for m in SHOCK if m[1] <= end]
        )
        for end in (4, 8, 9, 10, 11)
    }
    iea = {
        "2026-04": claims["iea_march_draw"] + claims["iea_april_draw"],
        "2026-08": claims["iea_cumulative_august"],
        "2026-09": claims["iea_cumulative_september"],
        "2026-10": claims["iea_cumulative_october"],
        "2026-11": observed,
    }
    n = sum(map(days, SHOCK))
    actual_demand = mean(new["patc_world"], SHOCK)
    year_ago = [(2025, m) for _, m in SHOCK]

    pair = [(2026, m) for m in range(3, 11)]
    reported = {}
    for code, crude, place in (("SA", "copr_sa", "Saudi Arabia"), ("KW", "copr_ku", "Kuwait")):
        series = jodi[code, "CRUDEOIL", "INDPROD"]
        reported[place] = {
            "jodi_loss": mean(series, PREWAR) - mean(series, pair),
            "eia_loss": mean(new[crude], PREWAR) - mean(new[crude], pair),
        }

    def china(months):
        flow = {
            k: mean(jodi["CN", "TOTCRUDE", c], months)
            for k, c in (("production", "INDPROD"), ("imports", "TOTIMPSB"), ("runs", "REFINOBS"))
        }
        flow["exports"] = mean(jodi["CN", "TOTCRUDE", "TOTEXPSB"], months)
        # JODI fills runs as this balance, so zero says nothing about Chinese stocks.
        flow["production_plus_net_imports_less_runs"] = (
            flow["production"] + flow["imports"] - flow["exports"] - flow["runs"]
        )
        flow["jodi_apparent_use"] = mean(jodi["CN", "TOTPRODS", "TOTDEMO"], months)
        flow["eia_use"] = mean(new["patc_ch"], months)
        return flow

    half_2025 = [(2025, m) for _, m in half]
    transit = {}
    q4 = [(2025, 10), (2025, 11), (2025, 12)]
    for quarter, months in QUARTERS.items():
        fell = (
            flows["Total oil flows through the Strait of Hormuz"]["4Q25"]
            - flows["Total oil flows through the Strait of Hormuz"][quarter]
        )
        lost = mean(output, q4) - mean(output, [(2026, m) for m in months])
        transit[quarter] = {
            "strait_flow_reduction": fell,
            "gulf_output_reduction": lost,
            "not_lost_at_the_well": fell - lost,
            "lng_bcf_per_day": flows[LNG][quarter],
            "lng_before_bcf_per_day": flows[LNG]["4Q25"],
        }

    vintages = {}
    for name in VINTAGES:
        vintage = read_steo(directory / f"iran-steo-{name}26.xlsx", ("3atab",))
        both = {m: vintage["patc_world"][m] - vintage["papr_world"][m] for m in SHOCK}
        vintages[name] = {
            "november_supply": vintage["papr_world"][2026, 11],
            "march_to_november_draw_mb": total(both, SHOCK),
            "march_to_july_draw_mb": total(both, SHOCK[:5]),
        }
    vintages["dec"] = {
        "november_supply": new["papr_world"][2026, 11],
        "march_to_november_draw_mb": draw_total,
        "march_to_july_draw_mb": total({m: counted[m]["total"] for m in SHOCK}, SHOCK[:5]),
    }

    # EIA's own published draw rows test the split. The bridge itself closes by definition.
    published = {
        "total": "t3_stchange_world",
        "balancing_item": "t3_stchange_noecd",
        "other_oecd_commercial": "t3_stchange_ooecd",
    }
    mismatch = {
        k: max(abs(counted[m][k] - new[row][m]) for m in SHOCK) for k, row in published.items()
    }
    supply_row = flows["World total oil supply"]
    steo = read_steo(directory / "iran-steo-nov26.xlsx", ("3atab",))["papr_world"]

    def quarter_mean(name, shift):
        index = int(name[2:]) * 4 + int(name[0]) - 1 + shift
        year, quarter = 2000 + index // 4, index % 4
        return mean(steo, [(year, quarter * 3 + i) for i in (1, 2, 3)])

    label_check = {
        name: max(abs(v - quarter_mean(q, shift)) for q, v in supply_row.items())
        for name, shift in (("as_labelled", 0), ("one_quarter_later", 1))
    }
    japan = jodi["JP", "CRUDEOIL", "CLOSTLV"]

    whole = summary(rows, SHOCK)
    methods = {k: summary(accounting(old, new, k), SHOCK) for k in ("rebased", "year_ago", "flat")}
    label = "{}-{:02d}".format
    result = {
        "coverage": {
            "disruption": "March through November 2026",
            "days": n,
            "eia_last_historical_month": "2026-11",
            "units": "mb/d for flows and mb for stocks",
        },
        "monthly": {
            label(*m): rows[m] | {"stocks": counted[m], "gulf_output": output[m]} for m in SHOCK
        },
        "phases": {
            name: summary(rows, [(2026, m) for m in months])
            | {"stocks": summary(counted, [(2026, m) for m in months])}
            for name, months in PHASES.items()
        },
        "nine_months": whole | {"stocks": summary(counted, SHOCK)},
        "nine_months_mb": {k: v * n for k, v in whole.items()},
        "stock_draw_mb": {
            k: total({m: counted[m][k] for m in SHOCK}, SHOCK) for k in counted[SHOCK[0]]
        },
        "methods": methods,
        "named_outside": outsiders(old, new, rows),
        "restoration": {
            "prewar_gulf_output": base,
            "trough_month": label(*trough),
            "trough": output[trough],
            "october": output[2026, 10],
            "november": output[2026, 11],
            "share_of_fall_restored_october": (output[2026, 10] - output[trough])
            / (base - output[trough]),
            "share_of_fall_restored_november": (output[2026, 11] - output[trough])
            / (base - output[trough]),
        },
        "outside_gulf": {
            "opec_spare_capacity_january": new["cops_opec"][2026, 1],
            "of_which_middle_east": new["cops_opec_r05"][2026, 1],
            "us_above_plan": mean(us_gain, SHOCK),
            "change_from_prewar": mean(outside, SHOCK) - mean(outside, PREWAR),
            "change_from_year_ago": mean(outside, SHOCK) - mean(outside, year_ago),
        },
        "april_to_september_stocks_mb": half_draw
        | {
            "government_and_china_draw": government,
            "named_draw": named,
            "balancing_item_unnamed": half_draw["balancing_item"] - named,
            "share_of_balancing_item_named": named / half_draw["balancing_item"],
            "share_of_total_draw_named": 1
            - (half_draw["balancing_item"] - named) / half_draw["total"],
        },
        "observed_stock_check_mb": {
            k: {
                "eia_implied_draw": through[k],
                "iea_observed_draw": float(iea[k]),
                "difference": through[k] - iea[k],
                "provisional_50mb": "pass" if abs(through[k] - iea[k]) <= 50 else "fail",
            }
            for k in iea
        },
        "draw_sensitivity": {
            "half_use_cutoff_mb": n * (whole["supply_gap"] / 2 - whole["planned_build"]),
            "missing_use_with_iea_mb": n * (whole["supply_gap"] - whole["planned_build"])
            - observed,
            "lower_use_share_pct": {
                "implied": 100 * whole["lower_use"] / whole["supply_gap"],
                "stitched": 100
                * (whole["supply_gap"] - whole["planned_build"] - observed / n)
                / whole["supply_gap"],
            },
        },
        "demand_from_observed_stocks": {
            "eia_use": actual_demand,
            "eia_supply_plus_iea_stock_draw": mean(new["papr_world"], SHOCK) + observed / n,
            "year_ago_use": mean(new["patc_world"], year_ago),
        },
        "government_reported_output": reported,
        "japan_crude_draw_march_to_september_mb": {
            "jodi_all_crude": japan[2026, 3] - japan[2026, 9],
            "eia_government_oil": government["Japan"],
        },
        "eia_published_row_max_difference": mismatch,
        "security_page_supply_row_max_error": label_check,
        "china_april_to_september": {"2025": china(half_2025), "2026": china(half)},
        "transit": transit,
        "forecast_vintages": vintages,
        "eia_use_change_from_year_ago": {
            "2Q26": mean(new["patc_world"], half[:3]) - mean(new["patc_world"], half_2025[:3]),
            "3Q26": mean(new["patc_world"], half[3:]) - mean(new["patc_world"], half_2025[3:]),
        },
        "claims": claims,
    }
    return rounded(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    text = json.dumps(build(args.input), indent=2) + "\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
