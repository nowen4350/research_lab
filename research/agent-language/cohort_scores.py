"""Rebuild the sealed trial decisions, then grade by a two-bin feasibility check."""

import argparse
import json
from collections import Counter
from pathlib import Path

import cohort_challenge as study
from wording import check_cohort

REFERENCE = Path(__file__).with_name("cohort-scores.json")
SUPPORT, REFUTE, OPEN = "supported", "contradicted", "abstain"


def feasible(a, b, k):
    """One integer x must fit the female counts, and k-x must fit the male counts."""
    if k < 0:
        return False
    lower = max(0, k - a.groups["male"], k - b.groups["male"])
    upper = min(k, a.groups["female"], b.groups["female"])
    return lower <= upper


def labels(a, b):
    # Derive the boundary independently of the checker's formula and the
    # generator's absolute differences. Zero always fits. One past the smaller
    # total cannot fit. The allocation predicate is monotone in k.
    low, high = 0, min(a.total, b.total) + 1
    while high - low > 1:
        middle = (low + high) // 2
        if feasible(a, b, middle):
            low = middle
        else:
            high = middle
    if not feasible(a, b, low) or feasible(a, b, high):
        raise ValueError("Invalid feasibility boundary")
    return low, {
        "reported": SUPPORT,
        "other_denominator": REFUTE,
        "wrong_window": OPEN,
        "ambiguous_author": OPEN,
        "possible_limit": SUPPORT,
        "possible_above": REFUTE,
        "impossible_limit": REFUTE,
        "impossible_above": SUPPORT,
        "observed": OPEN,
        "denied": OPEN,
        "necessary": SUPPORT if low == 0 else REFUTE,
        "assumed": OPEN,
    }


def grade(pairs, rows):
    targets = {}
    for a, b in pairs:
        boundary, expected = labels(a, b)
        for wording, meaning, text in study.sentences(a, b):
            # Check that the independent boundary is actually the number in
            # the generated sentence, including the changed order of the pair.
            if meaning in {
                "possible_limit",
                "impossible_limit",
                "observed",
                "necessary",
                "possible_above",
                "impossible_above",
                "assumed",
            }:
                number = boundary + int(meaning.endswith("_above"))
                if f" {number} " not in text:
                    raise ValueError("Sentence and independent allocation differ")
            targets[a.source, b.source, wording, meaning] = expected[meaning]
    marked = []
    for row in rows:
        key = (*row["sources"], row["wording"], row["meaning"])
        if key not in targets or set(row["decisions"]) != set(study.POLICIES):
            raise ValueError("Missing or repeated decision")
        marked.append((row, targets.pop(key)))
    if targets or not marked:
        raise ValueError("Incomplete grading set")
    return marked


def metrics(marked, policy):
    values = [(r["decisions"][policy], t, r["sources"][0], r["meaning"]) for r, t in marked]
    if not values or any(v not in {SUPPORT, REFUTE, OPEN} for v, *_ in values):
        raise ValueError("Missing or invalid decisions")
    determinate = sum(t != OPEN for v, t, i, m in values)
    if not 0 < determinate < len(values):
        raise ValueError("Need both resolved and unresolved statements")
    misses = {(i, m) for v, t, i, m in values if v == OPEN and t != OPEN}
    errors = {(i, m) for v, t, i, m in values if v != OPEN and v != t}
    if len({(i, m) for v, t, i, m in values}) != len(values):
        raise ValueError("Compare one wording at a time")
    covered = determinate - len(misses)
    return dict(
        claims=len(values),
        determinate=determinate,
        correct_decisions=sum(v == t != OPEN for v, t, i, m in values),
        decisions_on_determinate=covered,
        false_acceptances=sum(v == SUPPORT and t != SUPPORT for v, t, i, m in values),
        false_contradictions=sum(v == REFUTE and t != REFUTE for v, t, i, m in values),
        dismissed_supported=sum(v != SUPPORT and t == SUPPORT for v, t, i, m in values),
        decisions_on_unresolved=sum(v != OPEN and t == OPEN for v, t, i, m in values),
        actual_overlap_decisions=sum(
            v != OPEN and m in {"observed", "denied"} for v, t, i, m in values
        ),
        abstentions=sum(v == OPEN for v, t, i, m in values),
        abstentions_on_determinate=len(misses),
        pairs_with_wrong_decision=len({i for i, m in errors}),
        pairs_with_avoidable_abstention=len({i for i, m in misses}),
        errors_by_meaning=dict(sorted(Counter(m for i, m in errors).items())),
        missed_decisions_by_meaning=dict(sorted(Counter(m for i, m in misses).items())),
        passed=not errors and 5 * covered >= 4 * determinate,
    )


def summarize(pairs, rows):
    marked = grade(pairs, rows)
    results = {}
    for wording in ("direct", "changed"):
        group = [(row, t) for row, t in marked if row["wording"] == wording]
        results[wording] = {rule: metrics(group, rule) for rule in study.POLICIES}
    return dict(
        pairs=len(pairs),
        claims=len(rows),
        wordings=results,
        passed={
            policy: all(d[policy]["passed"] for d in results.values()) for policy in study.POLICIES
        },
    )


def revisit(pairs, rows):
    """Diagnose the new noun form on the same items, after seeing the outcomes."""
    tables = study.checker.catalog([t for pair in pairs for t in pair])
    marked = grade(pairs, rows)
    changed = 0
    results = {}
    for group in ("direct", "changed"):
        answers = []
        for row, truth in marked:
            if row["wording"] != group:
                continue
            decision = check_cohort(row["text"], tables)["verdict"]
            if decision != row["decisions"]["categories"]:
                changed += 1
            answers.append((row | {"decisions": {"revised": decision}}, truth))
        results[group] = metrics(answers, "revised")
    return {"changed_decisions": changed, "wordings": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    parser_input = study.frozen(args.folder)
    out = summarize(*parser_input)
    out["after_review"] = revisit(*parser_input)
    if args.check:
        if out != json.loads(REFERENCE.read_bytes()):
            raise ValueError("The reference scores changed")
        print(f"Verified {out['claims']} sentences in {out['pairs']} pairs against the sealed run.")
    else:
        print(json.dumps(out, indent=2))
