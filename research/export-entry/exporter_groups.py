"""Compare whole frozen queues within each post hoc exporter population."""

import json
from collections import Counter

import duckdb
from persistence import refresh_outcomes
from product_leads import HERE, confirm, report
from threshold import reference, score


def scopes(flag, total):
    if flag not in (True, False) or total is None:
        raise ValueError("Missing baseline information")
    return {"all": True, "ranked": flag, "10B": total >= 10**10, "100B": total >= 10**11}


def compare(items, baseline, expected):
    output = {}
    for subset in scopes(True, 0):
        selected = {k: v for k, v in items.items() if baseline[k][subset]}
        results = report(selected, baseline="industry", contrast="exact")
        if subset == "all" and results != expected:
            raise ValueError("Failed all-queue control")
        table = results["scores"]
        out = table["all"]
        output[subset] = dict(
            queues=len(selected),
            countries=results["countries"],
            industry=out["industry"]["per_100"][0],
            exact=out["exact"]["per_100"][0],
            difference=out["exact"]["per_100"][2:],
            resampled=results["exact_gain_intervals"][0],
            missing=[out[k]["missing"] for k in ("industry", "exact")],
            by_cohort={k: v["exact"]["per_100"][2] for k, v in table.items() if k != "all"},
        )
    return output


def membership(db, items):
    data = db.execute("""SELECT year,country_id,c.country_iso3_code,CAST(in_rankings AS BOOLEAN),
            a.export_value FROM base.hs92_country_year a
            JOIN base.location_country c USING(country_id)
            WHERE year IN (2004,2009,2014,2019)""").fetchall()
    info = {(y, c): scopes(flag, total) for y, c, _, flag, total in data if (y, c) in items}
    iso = {c: v for _, c, v, _, _ in data}
    if len(info) != len(items) or len(data) != len({(y, c) for y, c, *_ in data}):
        raise ValueError("Baseline lookup")
    return info, iso


def run(db):
    lock, items = reference(db)
    confirm(lock, "threshold-lock.json")
    info, iso = membership(db, items)
    old = score(items)
    if old != json.loads((HERE / "threshold.json").read_bytes()):
        raise ValueError("Threshold replay")
    for v in old["scores"].values():
        del v["fraction"]
    direct = compare(items, info, old)
    refresh_outcomes(db, items, 1_000_000)
    expected = json.loads((HERE / "persistence.json").read_bytes())["1000000"]
    follow = compare(items, info, expected)
    counts = Counter()
    locations = Counter()
    for key, block in items.items():
        for row, w in block:
            if row[4] or not (w.industry or w.exact):
                continue
            gap = w.industry - w.exact
            side = "industry" if gap > 0 else "exact" if gap < 0 else "equal"
            counts[("ranked/" if info[key]["ranked"] else "other/") + side] += 1
            if side == "industry":
                locations[iso[key[1]]] += 1
    if sum(counts.values()) != 610 or sum(locations.values()) != 120:
        raise ValueError("Changed audit population")
    return dict(
        single=direct,
        sustained=follow,
        unresolved=dict(sorted(counts.items())),
        most_industry=locations.most_common(4),
    )


if __name__ == "__main__":
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        print(json.dumps(run(db), indent=2))
