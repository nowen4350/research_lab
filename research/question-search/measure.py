"""Summarize a fixed set of reading orders against independent judgments."""

import hashlib
from collections import Counter

from commitment import POLICIES
from comparison import compare, influential, summarize
from materials import NEEDS


def slices(cases, method, slots=5):
    return [(orders[method][:slots], grades) for orders, grades in cases]


def paired(cases, method="question", slots=5, threshold=2):
    return compare([(o["summary"][:5], o[method][:slots], g) for o, g in cases], threshold)


def block(cases):
    return dict(
        cases=len(cases),
        hits={p: summarize(slices(cases, p))["hits"] for p in POLICIES},
        question_vs_summary=paired(cases),
    )


def main_results(cases):
    result = {}
    for name in POLICIES:
        result[name] = dict(
            first_read=summarize(slices(cases, name, 1))["hits"],
            five_reads=summarize(slices(cases, name)),
            either_positive_grade=summarize(slices(cases, name), 1)["hits"],
        )
        if name != "summary":
            result[name]["vs_summary"] = paired(cases, name)
    return result


def conditioned(cases):
    kept = []
    for orders, grades in cases:
        judged = {name: [i for i in orders[name] if grades.get(i, -1) >= 0] for name in POLICIES}
        if len(judged["summary"]) >= 5:
            kept.append((judged, grades))
    return block(kept) if kept else {"cases": 0}


def lookup(cases):
    group = [(o, g) for o, g in cases if "context" in o]
    return dict(
        cases=len(group),
        five_summary_reads=summarize(slices(group, "summary")),
        with_context=[
            dict(
                lookup_cost=cost,
                reads=5 - cost,
                **summarize(slices(group, "context", 5 - cost)),
                vs_summary=paired(group, "context", 5 - cost),
            )
            for cost in range(5)
        ],
    )


def coverage(cases, available):
    total = Counter()
    for orders, grades in cases:
        positives = {i for i, g in grades.items() if g == 2}
        pool = set(orders["summary"])
        reached = pool & positives
        total.update(
            dict(
                judged_pairs=sum(g >= 0 for g in grades.values()),
                definite_pairs=len(positives),
                definite_pairs_available=len(positives & available),
                definite_pairs_in_pool=len(reached),
                cases_with_definite=int(bool(positives)),
                cases_with_available_definite=int(bool(positives & available)),
                cases_with_definite_in_pool=int(bool(reached)),
                pool_slots=len(pool),
                judged_pool_slots=sum(grades.get(i, -1) >= 0 for i in pool),
            )
        )
    return dict(total)


def pending(rows, judgments):
    """Private follow-up queue with no method, ranking, grade or case narrative."""
    needed = []
    missing = 0
    for row in rows:
        year, topic = row["year"], row["topic"]
        grades = judgments[year, topic]
        old, new = (row["orders"][name][:5] for name in ("summary", "question"))
        missing += sum(grades.get(i, -1) < 0 for i in set(old) | set(new))
        for pmc in influential(old, new, grades):
            needed.append((year, topic, pmc))
    # Reproducible order, independent of which method surfaced the paper.
    needed.sort(key=lambda x: hashlib.sha256(str(x).encode()).digest())
    info = dict(
        unjudged_pairs=missing,
        potentially_decisive=len(needed),
        cases=len({(y, i) for y, i, _ in needed}),
    )
    return info, [dict(year=y, topic=i, pmc=pmc) for y, i, pmc in needed]


def evaluate(rows, judgments, available):
    if not rows or {(r["year"], r["topic"]) for r in rows} != judgments.keys():
        raise ValueError("Rankings and judgment topics must agree")

    def group(year=None, kind=None):
        return [
            (r["orders"], judgments[r["year"], r["topic"]])
            for r in rows
            if (year is None or year == r["year"]) and (kind is None or kind == r["kind"])
        ]

    cases = group()
    years = {str(y): block(group(year=y)) for y in (2014, 2015)}
    results = main_results(cases)
    q = results["question"]
    promote = (
        q["vs_summary"]["net"] > 0
        and q["five_reads"]["hits"] > results["wrong"]["five_reads"]["hits"]
        and all(d["question_vs_summary"]["net"] >= 0 for d in years.values())
    )
    return dict(
        cases=len(cases),
        coverage=coverage(cases, available),
        policies=results,
        by_year=years,
        by_question={k: block(group(kind=k)) for k in NEEDS},
        either_grade_question_vs_summary=paired(cases, threshold=1),
        judged_only=conditioned(cases),
        working_diagnosis=lookup(cases),
        follow_up=pending(rows, judgments)[0],
        promote_question=promote,
        robust_to_missing=q["vs_summary"]["possible_net"][0] > 0,
    )


def transfer(rows, judgments, available, eligible):
    """Evaluate only the new cohort. Separate collection losses from ranking losses."""
    if (
        not rows
        or {r["year"] for r in rows} != {2016}
        or {(2016, r["topic"]) for r in rows} != judgments.keys()
        or not available <= eligible
    ):
        raise ValueError("Unexpected transfer cohort or index")
    cases = [(r["orders"], judgments[2016, r["topic"]]) for r in rows]
    positive = [{p for p, g in grades.items() if g == 2} for _, grades in cases]
    not_reachable = [c for c, d in zip(cases, positive, strict=True) if not d & available]
    counts = coverage(cases, available)
    counts.update(
        cases_with_eligible_definite=sum(bool(d & eligible) for d in positive),
        definite_pairs_eligible=sum(len(d & eligible) for d in positive),
        definite_pairs_in_five={
            name: sum(len(set(o[name][:5]) & d) for (o, _), d in zip(cases, positive, strict=True))
            for name in POLICIES
        },
    )
    results = main_results(cases)
    q = results["question"]
    return dict(
        cases=len(cases),
        coverage=counts,
        policies=results,
        without_known_index_match=block(not_reachable) if not_reachable else {"cases": 0},
        by_question={
            k: block([c for c, r in zip(cases, rows, strict=True) if r["kind"] == k]) for k in NEEDS
        },
        either_grade_question_vs_summary=paired(cases, threshold=1),
        judged_only=conditioned(cases),
        follow_up=pending(rows, judgments)[0],
        repeated_advantage=q["vs_summary"]["net"] > 0
        and q["five_reads"]["hits"] > results["wrong"]["five_reads"]["hits"],
        robust_to_missing=q["vs_summary"]["possible_net"][0] > 0,
    )
