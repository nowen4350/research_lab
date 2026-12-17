"""Render an offline reader and a numerical summary without distributing article text."""

import argparse
import json
import re
from pathlib import Path

from borrowing import studies
from decision import study_value
from replay import POLICIES
from retrieval import examples

HERE = Path(__file__).parent
TRIALS = {
    "NCT03233191": "Tomosynthesis and advanced breast cancer",
    "NCT06636370": "DENSE-2 and interval cancers",
    "NCT07710885": "Advanced biliary cancer and overall survival",
    "NCT02047994": "GISTAR and gastric cancer mortality",
}


def read(folder, name):
    return json.loads((folder / f"{name}.json").read_bytes())


def show_queries(rows, traces):
    queries = {r["key"]: r for r in rows}
    result = []
    for q in examples():
        source = queries[q.key]
        signals = {r["pmid"]: r for r in traces[q.key]}
        top = []
        for paper in source["ids"]["context"][:5]:
            facts = signals[paper]
            prompt = source["prompts"][str(paper)]
            top.append(
                {
                    "id": paper,
                    "year": facts["year"],
                    "role": facts["role"],
                    "matched": prompt["matched"],
                    "trial": prompt["trial_ids"],
                }
            )
        if list(q.targets) != source["targets"] or not top:
            raise ValueError("Search targets changed. Rebuild the panel")
        result.append(
            {
                "key": q.key,
                "query": q.query,
                "ranks": source["ranks"],
                "top": top,
                "concepts": source["concepts"],
                "targets": q.targets,
                "endpoint": q.endpoint,
            }
        )
    return result


def receipt(folder):
    trend = read(folder, "frontier")
    audit = read(folder, "audit")
    replay = read(folder, "trec/replay")
    retrieval = read(folder, "retrieval")
    context = read(folder, "trec/context")
    full_text = read(folder, "ei/allocation")
    if len({x["snapshot"] for x in (audit, replay, retrieval, trend, context, full_text)}) != 1:
        raise ValueError("Mixed PubMed versions")
    if audit["version"] != trend["registry"]:
        raise ValueError("Mixed registry versions")
    effects = read(folder, "borrowing")
    recovery = read(folder, "trec/recovery")
    report = {
        "years": [1980, 2026],
        "registry_date": trend["registry"]["dataTimestamp"],
        "screened_titles": trend["screened"],
        "trial_registrations": trend["unique_trials"],
        "publication_topics": trend["trend"],
        "registry_searches": trend["registry_counts"],
        "registry_links": audit["links"],
        "chronology": audit["chronology"],
        "cohorts": audit["cohorts"],
        "corroborated": audit["corroborated"],
        "suggestions": audit["followups"],
        "records_after_expansion": audit["retrieval_records"],
        "known_reports": audit["panel"],
        "registry_retrieval": audit["registry"],
        "trec": {k: v for k, v in replay.items() if k not in {"cases", "snapshot"}},
        "budgets": audit["retro"]["budgets"],
        "lookup": context["result"],
        "full_text": {k: v for k, v in full_text.items() if k != "snapshot"},
        "sole_top_matches": audit["retro"]["sole_grade_2"],
        "coverage": [x for x in audit["retro"]["years"] if x["year"] % 5 == 0 or x["year"] == 2018],
        "borrowing": {
            k: {
                m: dict(total_score=round(s["sum_log_score"], 4), coverage=s["coverage"])
                for m, s in value.items()
            }
            for k, value in effects.items()
        },
        "projection_errors": trend["backtest"],
        "matched_errors": trend["matched"],
    }
    horizon = [
        dict(nct=x["nct"], name=TRIALS[x["nct"]], year=x["year"])
        for x in trend["readouts"]
        if x["nct"] in TRIALS
    ]
    if len(horizon) != len(TRIALS):
        raise ValueError("Recheck trial watchlist against current status")
    cases = []
    for row in replay["cases"]:
        case = {k: row[k] for k in ("key", "site", "gene", "eligible", "grade2")}
        case["paths"] = {
            k: [
                [i, g]
                for i, g in zip(
                    row["policies"][k]["path"], row["policies"][k]["grades"], strict=True
                )
            ]
            for k in POLICIES
        }
        cases.append(case)
    estimates = [[r.pmid, round(r.y, 6), round(r.se, 6)] for r in studies()]
    directions = [
        {"burden": x / 20, **study_value(1.5, 1.5, 2.7 / 3.92, x / 20, 2.5)} for x in range(0, 101)
    ]
    evidence = {}
    for k, trial in (("D5", "NCT04838756"), ("D1", "NCT01315015"), ("B3", "NCT02989857")):
        evidence[trial] = {
            str(x["pmid"]): x["role"] for x in audit["traces"][k] if trial in x["routes"]
        }
    data = {
        "budget": report["budgets"],
        "panel": show_queries(retrieval["rows"], audit["traces"]),
        "lookup": report["lookup"],
        "full": report["full_text"],
        "cases": cases,
        "errors": trend["backtest"],
        "matched": trend["matched"],
        "suggestions": audit["followups"],
        "watch": sorted(horizon, key=lambda x: x["year"]),
        "history": trend["trend"],
        "models": effects["reference"],
        "methods": estimates,
        "sweep": directions,
        "diagnostic": recovery,
        "evidence": evidence,
        "registry": trend["registry_counts"],
        "registryDate": trend["registry"]["dataTimestamp"][:10],
    }
    return report, data


def render(folder, destination):
    report, data = receipt(folder)
    data_json = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    template = (HERE / "reader.html").read_text()
    template = template.replace("/*STYLES*/", (HERE / "reader.css").read_text())
    template = template.replace("/*SCRIPT*/", (HERE / "reader.js").read_text())
    if template.count("/*RESULTS*/") != 1:
        raise ValueError("Need one data insertion point")
    page = template.replace("/*RESULTS*/", data_json.replace("<", r"\u003c"))
    if re.search(r"(?i)<script[^>]+src=|/home/|/srv/|\.ts\.net|r2://|\bpubmed\d+n\d+-", page):
        raise ValueError("Unexpected external dependency or private locator")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page)
    (folder / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(destination, len(page.encode()), "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    render(args.folder, args.destination)
