"""Two locked tests. Report the gaps even if one of the tests stays open."""

import json

import articles
import magnet_test


def pair(series, year, months):
    def total(y):
        keys = [str(y * 100 + m) for m in months]
        observed = [series.get(k) for k in keys]
        return None if None in observed else int(sum(observed))

    return [total(year - 1), total(year)]


def path(series, year, start=3, end=12):
    """Signed differences. Do not restart a running total after a missing month."""
    gap = worst = 0
    bottom = caught = None
    used = 0
    for month in range(start, end + 1):
        x, y = pair(series, year, [month])
        if None in (x, y):
            break
        used += 1
        gap += y - x
        if gap < worst:
            worst = gap
            bottom = month
        if worst < 0 and gap >= 0 and caught is None:
            caught = month
    return {
        "months": used,
        "minimum": worst if used else None,
        "lowest_month": bottom,
        "first_return": caught,
        "final": gap if used else None,
    }


def comparisons(series, unit):
    kg = unit == "kg"
    result = {}
    for y in (2024, 2025, 2026):
        a, b = ([5], [8, 9]) if kg else ([6, 7], [9, 10])
        stop = 9 if kg else 10 if y == 2026 else 12
        result[str(y)] = {
            "early": pair(series, y, a),
            "late": pair(series, y, b),
            "decision": (magnet_test if kg else articles).score(series, y),
            "march_path": path(series, y, 3, stop),
        }
        if not kg:
            result[str(y)]["jan_feb"] = pair(series, y, [1, 2])
            result[str(y)]["jan_through_cut"] = pair(series, y, range(1, stop + 1))
    return result


def collect(src):
    for module, key in [(magnet_test, "magnets"), (articles, "articles")]:
        if module.lock() != json.loads((module.HERE / f"{key}-lock.json").read_bytes()):
            raise ValueError("Protocol changed")
    export = {}
    counts = {"china": {}, "world": {}, "rest": {}}
    empty = 0
    for year in range(2023, 2027):
        for month in range(1, 11 if year == 2026 else 13):
            period = str(year * 100 + month)
            if 3 <= month <= 9:
                filename = "metalmay" if period == "202405" else "mag" + period
                doc = json.loads((src / f"{filename}.json").read_bytes())
                if doc.get("error"):
                    raise ValueError("Check exporter request")
                empty += not doc["data"]
                mass = magnet_test.kg(doc, period)
                if mass is not None and mass != int(mass):
                    raise ValueError("Retain fractional kilograms")
                export[period] = mass
            filename = "may24" if period == "202405" else "art" + period
            cn, world = articles.counts(json.loads((src / f"{filename}.json").read_bytes()), period)
            counts["china"][period] = cn
            counts["world"][period] = world
            counts["rest"][period] = None if None in (cn, world) else world - cn
    deficits = {}
    for key, series in counts.items():
        cumulative = []
        for cutoff in range(3, 13):
            earlier, later = pair(series, 2025, range(3, cutoff + 1))
            cumulative.append(max(0, earlier - later))
        deficits[key] = cumulative
    return {
        "march_2025_cumulative_shortfall": deficits,
        "mass": {
            "months": len(export),
            "empty": empty,
            "with_kg": sum(x is not None for x in export.values()),
            "china_export_kg": comparisons(export, "kg"),
        },
        "articles": {
            "months": len(counts["world"]),
            "complete": sum(x is not None for x in counts["rest"].values()),
            "us_imports": {k: comparisons(series, "units") for k, series in counts.items()},
        },
    }
