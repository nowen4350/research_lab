"""Cross-sections of lost cooling. Release weighted groups only. See households.md."""

import csv
from collections import Counter, defaultdict
from itertools import product
from math import isfinite, sqrt
from operator import itemgetter

from openpyxl import load_workbook
from service_rules import cell, decisions, income

WEIGHTS = ["NWEIGHT"] + [f"NWEIGHT{i}" for i in range(1, 61)]
CELLS = list(product([False, True], repeat=2))


def tally(path, year):
    columns = (
        "DOEID",
        "NOACBROKE",
        "NOACEL",
        "NOACDAYS",
        "MONEYPY",
        "TYPEHUQ",
        "CDD65",
        "ZNOACBROKE",
        "ZNOACEL",
        "ZNOACDAYS",
    )
    extras = ("NUMWWAC", "ACEQUIPM_PUB", "ACEQUIPAUXTYPE_PUB") if year == 2020 else ()
    totals = defaultdict(lambda: [0.0] * 61)
    counts = Counter()
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = csv.reader(stream)
        names = next(data)
        if len(names) != len(set(names)):
            raise ValueError("Duplicate field")
        select = itemgetter(*(names.index(k) for k in columns + extras))
        wts = itemgetter(*(names.index(k) for k in WEIGHTS))
        for row in data:
            ident, b, e, d, i, h, c, z1, z2, zd, *opts = map(int, select(row))
            weights = list(map(float, wts(row)))
            if ident in seen or len(row) != len(names):
                raise ValueError("Duplicate household or incomplete row")
            if weights[0] <= 0 or any(x < 0 or not isfinite(x) for x in weights):
                raise ValueError("Invalid weights")
            if {b, e, z1, z2} - {0, 1} or zd not in (-2, 0, 1):
                raise ValueError("Unsupported responses")
            seen.add(ident)
            bracket = income(i, year)
            group = cell(h, c)
            tags = ["all", ("households", bracket), ("cell", group), ("base", bracket, group)]
            if b:
                tags.extend(["b", ("b", bracket), ("broken", bracket, group)])
            if e:
                tags.append("e")
            if not (z1 or z2):
                tags.append("complete")
                if b:
                    tags.append("complete_b")
                if e:
                    tags.append("complete_e")
            if b and e:
                tags.append("both")
            if b and not e:
                tags.append("only")
                if not 1 <= d <= 366:
                    tags.append("invalid_duration")
                if d >= 30:
                    tags.append("long")
                if not (z1 or z2 or zd):
                    tags.append("complete_only")
                    if d >= 30:
                        tags.append("complete_long")
            if opts:
                n, main, aux = opts
                if n > 0:
                    tags.append("window_any")
                    tags.append(("n", min(n, 4)))
                if main == 4:
                    tags.extend(["window_main", ("window", bracket)])
                    if n == 1 and aux == 0:
                        tags.append("window_single")
                        if b:
                            tags.append("window_single_b")
            for tag in tags:
                counts[tag] += 1
                values = totals[tag]
                for j, w in enumerate(weights):
                    values[j] += w
    if not seen:
        raise ValueError("Empty sample")
    return totals, counts


def estimates(totals, j, year, invalid):
    def t(key):
        return totals[key][j]

    def share(a, b):
        return t(a) / t(b) if t(b) > 0 else None

    def standardized(g):
        mix = [share(("broken", g, k), ("base", g, k)) for k in CELLS]
        if None in mix:
            return None
        return sum(q * share(("cell", k), "all") for q, k in zip(mix, CELLS, strict=True))

    lo, hi = standardized("low"), standardized("high")
    result = {k + "_million": t(k) / 1e6 for k in ("all", "b", "e", "both", "only", "long")}
    result.update(
        {
            "b_rate": share("b", "all"),
            "e_rate": share("e", "all"),
            "low_rate": share(("b", "low"), ("households", "low")),
            "high_rate": share(("b", "high"), ("households", "high")),
            "low_std": lo,
            "high_std": hi,
            "gradient": lo / hi if hi and lo is not None else None,
            "mechanism": share("b", "e"),
            "duration": None if invalid else share("long", "only"),
            "complete_b_rate": share("complete_b", "complete"),
            "complete_mechanism": share("complete_b", "complete_e"),
            "complete_duration": share("complete_long", "complete_only"),
        }
    )
    if year == 2020:
        for k in ("window_any", "window_main", "window_single", "window_single_b"):
            result[k + "_million"] = t(k) / 1e6
        result["window_single_b_rate"] = share("window_single_b", "window_single")
        result["window_main_low_rate"] = share(("window", "low"), ("households", "low"))
        result["window_4_capped_million"] = sum(k * t(("n", k)) for k in range(1, 5)) / 1e6
    return result


def jackknife(values):
    if len(values) != 61:
        raise ValueError("Full sample plus sixty replicates required")
    theta = values[0]
    if theta is None:
        return {"estimate": None, "se": None}
    reps = values[1:]
    se = None if None in reps else sqrt(59 / 60 * sum((x - theta) ** 2 for x in reps))
    return {"estimate": round(theta, 7), "se": round(se, 7) if se is not None else None}


def study(path, year):
    totals, counts = tally(path, year)
    invalid = counts["invalid_duration"]
    stats = [estimates(totals, j, year, invalid) for j in range(61)]
    est = {k: jackknife([s[k] for s in stats]) for k in stats[0]}
    sample = {k: v for k, v in counts.items() if isinstance(k, str)}
    cells = {bracket: [counts["base", bracket, k] for k in CELLS] for bracket in ("low", "high")}
    decision = decisions(
        stats[0]["low_std"],
        stats[0]["high_std"],
        totals["b"][0],
        totals["e"][0],
        None if invalid else totals["long"][0],
        totals["only"][0],
    )
    return {"unweighted": sample, "cell_denominators": cells, "weighted": est}, decision


def tabulations(root):
    def data(n):
        w = load_workbook(root / f"house{n}.xlsx", read_only=True, data_only=True)
        values = list(w["data"].values)
        w.close()
        return values

    national, income_rows, regions = map(data, (1, 5, 6))
    types = {"homes": 6, "use": 8, "central": 16, "ductless": 17, "window": 18}
    if (
        "window or wall" not in national[17][0].lower()
        or "four or more" not in national[48][0].lower()
    ):
        raise ValueError("Equipment layout changed")
    totals = {k: national[row - 1][1] for k, row in types.items()}
    totals["window_4_capped"] = round(sum(i * national[44 + i][1] for i in range(1, 5)), 2)
    by = {
        key: {
            name: round(sum(income_rows[row - 1][j] for j in js), 2)
            for name, row in [("all", 6), ("main", 18)]
        }
        for key, js in [("under_20k", [2, 3, 4]), ("at_least_150k", [9])]
    }
    return {
        "national_million": totals,
        "income_million": by,
        "climate_main_million": dict(zip(regions[4][2:7], regions[17][2:7], strict=True)),
    }


def run(root):
    main, decision = study(root / "recs24.csv", 2024)
    earlier, _ = study(root / "recs20.csv", 2020)
    tables = tabulations(root)
    for key, estimate in [
        ("all_million", "homes"),
        ("window_main_million", "window"),
        ("window_4_capped_million", "window_4_capped"),
    ]:
        if abs(earlier["weighted"][key]["estimate"] - tables["national_million"][estimate]) > 0.06:
            raise ValueError("Microdata and published table diverge")
    return {"decisions": decision, "2024_preliminary": main, "2020": earlier, "tables_2020": tables}
