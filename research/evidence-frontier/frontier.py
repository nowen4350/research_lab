"""Historical reporting rates, projection stress tests and registry pipeline counts."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean, median

from corpus import TOPICS, inputs, registry_links

SUBJECTS = TOPICS[:3]
ACTIVE = {"ACTIVE_NOT_RECRUITING", "RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION"}
ROOT_YEAR = 2026
HORIZONS = (5, 10, 15, 20)
ENDPOINT = re.compile(
    r"overall survival|\bOS\b|mortality|quality of life|interval (?:breast )?cancers?|"
    r"advanced breast cancer|gastric cancer incidence|incidence of (?:\w+ ){0,2}gastric cancer",
    re.I,
)


def registry_table(registry):
    table = {}
    dated = []
    for topic, group in registry.items():
        counts = Counter()
        for nct, study in group.items():
            p = study["protocolSection"]
            status = p["statusModule"]
            state = status["overallStatus"]
            primary = status.get("primaryCompletionDateStruct", {})
            year = int(primary.get("date", "0000")[:4])
            type_date = primary.get("type")
            links = set(registry_links(study))
            posted = bool(study.get("hasResults"))
            counts["records"] += 1
            counts["unknown_status"] += state == "UNKNOWN"
            counts["any_publication_link"] += bool(links)
            if state == "COMPLETED" and type_date == "ACTUAL" and 0 < year <= 2023:
                counts["mature"] += 1
                counts["posted"] += posted
                counts["result_link"] += any(t == "RESULT" for _, t in links)
                counts["either_link_type"] += bool(links)
                counts["check_manually"] += not posted and not links
            if state not in ACTIVE:
                continue
            counts["active"] += 1
            if type_date != "ESTIMATED" or year <= ROOT_YEAR:
                continue
            measures = [
                o["measure"] for o in p.get("outcomesModule", {}).get("primaryOutcomes", [])
            ]
            for horizon in HORIZONS:
                if year <= ROOT_YEAR + horizon:
                    counts[f"within_{horizon}"] += 1
            if any(ENDPOINT.search(m) for m in measures):
                counts["outcome_words"] += 1
                dated.append(
                    {
                        "nct": nct,
                        "topic": topic,
                        "status": state,
                        "year": year,
                        "name": p["identificationModule"]["briefTitle"],
                        "outcomes": measures,
                    }
                )
        table[topic] = dict(counts)
    return table, dated


def annual(records, header):
    totals = {year: titled for year, _, titled in header["years"] if year < ROOT_YEAR}
    data = {(topic, y): Counter() for topic in TOPICS for y in totals}
    for paper in records.values():
        if paper.year not in totals:
            continue
        for topic in paper.topics:
            row = data[topic, paper.year]
            row["titles"] += 1
            row["abstracts"] += bool(paper.abstract)
            row["rct"] += paper.rct
            row["refs"] += bool(paper.refs)
            row["nct"] += bool(paper.registrations)
            row["synthesis"] += bool(set(paper.types) & {"Meta-Analysis", "Systematic Review"})
    return totals, data


def block(totals, data, topic, end):
    years = range(end - 4, end + 1)
    denom = sum(totals[y] for y in years)
    c = sum((data[topic, y] for y in years), Counter())
    return {
        "first": end - 4,
        "last": end,
        "titled_pubmed": denom,
        **{field: c[field] for field in ("titles", "abstracts", "rct", "refs", "nct", "synthesis")},
        "per_million": c["rct"] * 1_000_000 / denom,
    }


def projection(totals, data, topic, origin, distance):
    """Five-year rate held constant, or add the last ten years' change per year."""
    current = block(totals, data, topic, origin)["per_million"]
    old = block(totals, data, topic, origin - 10)["per_million"]
    return {"flat": current, "linear": max(0, current + distance * (current - old) / 10)}


def stress_test(totals, data, horizon, *, matched=False):
    # From a 2025 data cutoff, a horizon measured from December 2026 is H+1.
    distance = horizon + 1
    last = max(totals) - (max(HORIZONS) + 1 if matched else distance)
    origins = range(min(totals) + 14, last + 1)
    errors = {"flat": [], "linear": []}
    truth = []
    for origin in origins:
        for topic in SUBJECTS:
            observed = block(totals, data, topic, origin + distance)["per_million"]
            truth.append(observed)
            for method, prediction in projection(totals, data, topic, origin, distance).items():
                errors[method].append(abs(observed - prediction))
    if not truth or not sum(truth):
        raise ValueError("No usable backtest")
    return {
        "origins": len(origins),
        "first": min(origins),
        "last": max(origins),
        "comparisons": len(truth),
        "median_true_rate": median(truth),
        **{k: {"mae": mean(v), "wape": sum(v) / sum(truth)} for k, v in errors.items()},
    }


def analyze(folder):
    header, records, registry = inputs(folder)
    table, dated = registry_table(registry["studies"])
    totals, data = annual(records, header)
    if max(totals) != ROOT_YEAR - 1 or min(totals) != 1980:
        raise ValueError("Check the year range")
    result = {
        "snapshot": header["snapshot"],
        "registry": registry["version"],
        "screened": len(records),
        "unique_trials": len(set().union(*registry["studies"].values())),
        "registry_counts": table,
        "readouts": dated,
        "trend": {t: [block(totals, data, t, y) for y in range(1985, 2026, 5)] for t in TOPICS},
        "backtest": {h: stress_test(totals, data, h) for h in HORIZONS},
        "matched": {h: stress_test(totals, data, h, matched=True) for h in HORIZONS},
        "scenarios": {
            h: {t: projection(totals, data, t, ROOT_YEAR - 1, h + 1) for t in SUBJECTS}
            for h in HORIZONS
        },
    }
    (folder / "frontier.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["screened"], "screened PubMed titles and", result["unique_trials"], "unique trials"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    analyze(parser.parse_args().folder)
