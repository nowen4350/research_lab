"""Evaluate a fixed set of English programs on the evidence-frontier cache."""

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

from pairs import Index, Observations, Paper
from plan import TOPICS, History, Plan, Ranking, Search, compile_plan

HERE = Path(__file__).resolve().parent
SCREENS = ("biliary", "breast", "gastric")
STATUS = {
    "Retracted Publication",
    "Retraction of Publication",
    "Published Erratum",
    "Expression of Concern",
}


def read_records(path, through):
    """Validate the extract's declared coverage before using any title screen."""
    sys.path.insert(0, str(HERE.parent / "evidence-frontier"))
    try:
        import corpus
    finally:
        sys.path.pop(0)
    header, rows = corpus.read_cache(path)
    years = {year for year, n, _ in header.get("years", []) if n}
    if not set(range(1980, through + 1)) <= years:
        raise ValueError(f"Expected a PubMed extract covering 1980 through {through}")
    return header["snapshot"], rows


def read_cache(path, through):
    """Pass only the fields needed by the search."""
    snapshot, rows = read_records(path, through)
    screens = {name: [] for name in TOPICS}
    for r in rows.values():
        if STATUS.isdisjoint(r.types):
            p = Paper(r.pmid, r.year, r.title, r.refs)
            for t in r.topics:
                screens[t].append(p)
    return snapshot, screens


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def programs(topic, cutoff):
    base = compile_plan((HERE / "biliary.plan").read_text())
    history = History(topic, cutoff, cutoff - 9, base.search.history.minimum)
    return [
        Plan(replace(base.search, history=history, ranking=rank, disjoint=disjoint), cutoff + 5)
        for disjoint in (False, True)
        for rank in Ranking
    ]


def predict(history: History, searches: list[Search], papers: list[Paper]):
    index = Index(history, papers)
    count, selections = index.rank(searches)
    return {
        "historical_papers": len(index.papers),
        "historical_reference_lists": sum(bool(p.refs) for p in index.papers.values()),
        "candidates": len(index.pool),
        "eligible_pairs": count,
        "lists": [
            {
                "program": Plan(s).english(),
                "pairs": [index.evidence(pair) for pair in chosen],
            }
            for s, chosen in selections.items()
        ],
    }


def evaluate(plans: list[Plan], prediction, papers: list[Paper]):
    """Caller provides freshly computed predictions. Do not trust an edited ranking file."""
    history = plans[0].search.history
    index = Index(history, papers)
    obs = Observations(index, papers, plans[0].through)
    info = {k: v for k, v in prediction.items() if k != "lists"}
    info.update(
        {
            "later_papers": obs.count,
            "later_reference_lists": obs.with_refs,
            "later_pairs": len(obs.witnesses),
            "rankings": {},
        }
    )
    witnesses = []
    for p, ranking in zip(plans, prediction["lists"], strict=True):
        if Plan(p.search).english() != ranking["program"]:
            raise ValueError("Prediction is for a different search")
        pairs = [tuple(r["pair"]) for r in ranking["pairs"]]
        result = obs.check(p, pairs)
        first = result.pop("first")
        witnesses.append({"program": p.english(), "first": first})
        name = p.search.ranking.name.lower() + ("_disjoint" if p.search.disjoint else "")
        info["rankings"][name] = result
    return info, witnesses


def study(cache: Path, destination: Path, check: bool):
    """Write all forecasts before evaluating any of the later observations."""
    snapshot, screens = read_cache(cache, 2025)
    groups = {
        f"{topic}-{year}": programs(topic, year) for year in (2020, 2015) for topic in SCREENS
    }
    destination.mkdir(parents=True, exist_ok=False)
    forecasts = {}
    for key, plans in groups.items():
        h = plans[0].search.history
        print("Ranking", key, flush=True)
        forecasts[key] = predict(h, [p.search for p in plans], screens[h.topic])
    write(destination / "forecasts.json", forecasts)
    print("Forecasts frozen", digest(forecasts), flush=True)
    results = {}
    observations = {}
    for key, plans in groups.items():
        info, details = evaluate(plans, forecasts[key], screens[plans[0].search.history.topic])
        results[key] = info
        observations[key] = details
        hits = {method: s["hits"] for method, s in info["rankings"].items()}
        print(key, info["eligible_pairs"], info["later_pairs"], hits, flush=True)
    write(destination / "witnesses.json", observations)
    summary = {
        "snapshot": snapshot,
        "protocol_sha256": hashlib.sha256((HERE / "protocol.md").read_bytes()).hexdigest(),
        "forecasts_sha256": digest(forecasts),
        "witnesses_sha256": digest(observations),
        "results": results,
    }
    write(destination / "results.json", summary)
    if check:
        if summary != json.loads((HERE / "results.json").read_bytes()):
            raise ValueError("Replay differs from reference. Inspect the new output and snapshot.")
        print("All counts and digests matched.")


def write(path, obj):
    with path.open("x", encoding="utf-8") as out:
        json.dump(obj, out, indent=2)
        out.write("\n")
