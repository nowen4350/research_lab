"""Audit the links and construct an aggregate reading trace without exposing abstract text."""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from cohorts import review
from corpus import combined, read_cache, registry_links
from replay import POLICIES, cases
from retrieval import ARMS, PATTERNS, evaluate, examples, metrics, registry_questions

RESULTS = re.compile(r"(?:^|\s)(?:Results|Findings|Result|Outcomes)(?::|(?= [A-Z0-9]))\s*", re.I)
END = re.compile(r"(?:^|\s)(?:conclusions?|interpretation|funding|discussion)(?::|\s)", re.I)
FUTURE = re.compile(r"\b(?:will be|planned|expected|ongoing|forthcoming|yet to)\b", re.I)


def outcome_class(text, endpoint):
    """Distinguish a numerical result in a labeled section from a planned analysis."""
    tag = PATTERNS[endpoint]
    match = RESULTS.search(text)
    if match:
        body = END.split(text[match.end() :], maxsplit=1)[0]
        for sentence in re.split(r"(?<=[.?!])\s+", body):
            if tag.search(sentence) and re.search(r"\d", sentence) and not FUTURE.search(sentence):
                return "number in results"
    if any(tag.search(s) and FUTURE.search(s) for s in re.split(r"(?<=[.?!])\s+", text)):
        return "planned mention"
    return "mention only" if tag.search(text) else "unresolved"


def trial_edges(records, registry):
    edges = defaultdict(lambda: defaultdict(set))
    for record in records.values():
        for nct in record.registrations:
            edges[nct][record.pmid].add("text")
    for group in registry.values():
        for nct, trial in group.items():
            for pmid, kind in registry_links(trial):
                if pmid in records:
                    edges[nct][pmid].add(kind)
    return edges


def trail(records, edges, ranking, outcome):
    """Take the top ten results, follow one NCT edge and separate result candidates."""
    ids = set(ranking)
    linked = {nct for nct, group in edges.items() if ids.intersection(group)}
    for nct in linked:
        ids.update(edges[nct])
    result = []
    for i in sorted(ids):
        x = records[i]
        grade = outcome_class(x.abstract, outcome)
        result.append(
            {
                "pmid": i,
                "year": x.year,
                "role": grade,
                "original_rank": ranking.index(i) + 1 if i in ranking else None,
                "routes": {nct: sorted(edges[nct][i]) for nct in sorted(linked) if i in edges[nct]},
            }
        )
    return result


def candidate_followup(trace):
    """When the first paper lacks a numeric signal, suggest at most one same-trial read.

    Both reports must name the same identifier in their text. A registry link on
    its own can point to a related trial cited as background.
    """
    first = next((r for r in trace if r["original_rank"] == 1), None)
    if not first or first["role"] == "number in results":
        return None

    def named(row):
        return {nct for nct, sources in row["routes"].items() if "text" in sources}

    found = [r for r in trace if r["role"] == "number in results" and named(first) & named(r)]
    if len(found) != 1:
        return None
    return {
        "start": first["pmid"],
        "suggest": found[0]["pmid"],
        "via": sorted(named(first) & named(found[0])),
    }


def chronology(records, registry):
    """Flags are reasons for review. The recorded start can itself be incorrect."""
    counts = defaultdict(Counter)
    for group in registry.values():
        for trial, study in group.items():
            status = study["protocolSection"]["statusModule"]
            year = int(status.get("startDateStruct", {}).get("date", "0")[:4])
            for i, kind in set(registry_links(study)):
                row = counts[kind]
                row["pairs"] += 1
                if year and i in records:
                    row["comparable"] += 1
                    row["earlier"] += records[i].year < year
                    row["nct_in_text"] += trial in records[i].registrations
    return dict(counts)


def corroborated(records, registry, mentions):
    """Sensitivity sets. Registry references and textual NCTs are dependent signals."""
    pairs = {tuple(link) for link in mentions["links"]}
    panel = examples()
    reports = {}
    for include_derived in (False, True):
        subset = list(
            registry_questions(registry, panel, mentions=pairs, include_derived=include_derived)
        )
        rows = evaluate(records, registry, subset)
        reports["either" if include_derived else "result"] = comparison(rows)
    return reports


def missing(study):
    status = study["protocolSection"]["statusModule"]
    end = status.get("primaryCompletionDateStruct", {})
    return (
        status["overallStatus"] == "COMPLETED"
        and end.get("type") == "ACTUAL"
        and end["date"][:4] <= "2023"
        and not study.get("hasResults")
        and not set(registry_links(study))
    )


def cross_check(registry, mentions):
    pairs = {
        (n, i)
        for group in registry.values()
        for n, study in group.items()
        for i, _ in registry_links(study)
    }
    text = {tuple(link) for link in mentions["links"]}
    absent = {n for group in registry.values() for n, study in group.items() if missing(study)}
    return {
        "both": len(text & pairs),
        "text_only": len(text - pairs),
        "registry_only": len(pairs - text),
        "unlinked": len(absent),
        "unlinked_with_text": len(absent & {n for n, i in text}),
    }


def comparison(rows):
    return {
        "n": len(rows),
        "available": [sum(r["reachable"][j] for r in rows) for j in [0, 1]],
        "scores": metrics(rows),
        "per_topic": {
            t: metrics([r for r in rows if r["topic"] == t])
            for t in sorted({r["topic"] for r in rows})
        },
        "top_five_transitions": dict(
            Counter(
                "".join("1" if (r["ranks"][k] or 101) <= 5 else "0" for k in ARMS) for r in rows
            )
        ),
    }


def retrospective(folder, header):
    base = folder / "trec"
    trec, papers = read_cache(base / "judged.jsonl.gz")
    result = json.loads((base / "replay.json").read_text())
    if trec["snapshot"] != header["snapshot"] or result["snapshot"] != header["snapshot"]:
        raise ValueError("Wrong TREC snapshot")
    _, test, _ = cases(base, papers)
    series = []
    for y in range(1980, max(p.year for p in papers.values()) + 1):
        groups = [[v for i, v in q.labels.items() if papers[i].year <= y] for q in test]
        series.append(
            {
                "year": y,
                "judgments": sum(map(len, groups)),
                "one": sum(2 in values for values in groups),
                "two": sum(values.count(2) > 1 for values in groups),
            }
        )
    unique = []
    for q in test:
        full = [i for i, v in q.labels.items() if v == 2]
        if len(full) == 1:
            alt = max([g for i, g in q.labels.items() if i != full[0]], default=0)
            unique.append({"case": q.key, "pmid": full[0], "runner_up_grade": alt})
    budgets = {}
    for budget in range(1, 6):
        budgets[budget] = {}
        for arm in POLICIES:
            traces = [row["policies"][arm]["grades"][:budget] for row in result["cases"]]
            budgets[budget][arm] = {
                "hits": sum(2 in x for x in traces),
                "reads": sum(map(len, traces)),
            }
    return {"years": series, "sole_grade_2": unique, "budgets": budgets}


def run(folder):
    header, records, registry = combined(folder)
    links = json.loads((folder / "registry/mentions.json").read_bytes())
    samples = json.loads((folder / "retrieval.json").read_bytes())
    for source in (links, samples):
        if source["snapshot"] != header["snapshot"]:
            raise ValueError("Wrong snapshot")
    if samples["version"] != registry["version"]:
        raise ValueError("Wrong registry version")
    clinical = registry["studies"]
    edges = trial_edges(records, clinical)
    panel = [row for row in samples["rows"] if not row["key"].startswith("NCT")]
    external = [row for row in samples["rows"] if row["key"].startswith("NCT")]
    targets = {q.key: q for q in examples()}
    traces = {
        row["key"]: trail(records, edges, row["ids"]["context"], targets[row["key"]].endpoint)
        for row in panel
    }
    result = {
        "snapshot": header["snapshot"],
        "version": registry["version"],
        "panel": comparison(panel),
        "registry": comparison(external),
        "links": cross_check(clinical, links),
        "cohorts": review(records),
        "chronology": chronology(records, clinical),
        "corroborated": corroborated(records, clinical, links),
        "followups": {k: link for k, t in traces.items() if (link := candidate_followup(t))},
        "retro": retrospective(folder, header),
        "retrieval_records": len(records),
        "traces": traces,
        "families": {
            n: {i: sorted(types) for i, types in group.items()}
            for n, group in edges.items()
            if len(group) > 1
        },
    }
    if not result["links"]["both"] or not traces:
        raise ValueError("No links or no traces")
    (folder / "audit.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(result["links"], result["retro"]["sole_grade_2"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
