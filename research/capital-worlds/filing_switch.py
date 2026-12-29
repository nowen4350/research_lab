"""Constructive identification check, using only hypothetical missing answers.

The two completions preserve every applicant × decision and code × decision
count of positive statements. They also preserve retrieval status × decision.
The conditioning model's score at zero can still have either sign.
"""

import hashlib
import math
from collections import Counter, defaultdict
from itertools import combinations

from filing_support import complete, diagnostics, exact_partition, mobile, row
from scipy.optimize import brentq


def inclusions(items):
    """Exact marginal grant counts under uniform allocation at both margins."""
    edges = mobile([row(p, a) for p, a in items])
    den, awards = exact_partition(complete(edges, True), marginals=True)
    pi = {(k, c): z for (k, c, _, _), z in zip(edges, awards, strict=True)}
    for j in (0, 1):
        errors = Counter()
        for k, c, g, _ in edges:
            errors[(k, c)[j]] += den * g - pi[k, c]
        if any(errors.values()):
            raise ValueError("Uniform reallocation changed a margin")
    return den, pi


def rectangles(hidden, terms):
    """All possible four-label moves preserving three sets of margins."""
    together = defaultdict(list)
    buckets = defaultdict(list)
    for i, (p, _) in enumerate(hidden):
        buckets[p.name, p.label].append(i)
    for indices in buckets.values():
        for i, j in combinations(sorted(indices, key=lambda k: hidden[k][0].code), 2):
            together[hidden[i][0].code, hidden[j][0].code, hidden[i][0].label].append((i, j))
    for group in together.values():
        for (i, j), (k, end) in combinations(group, 2):
            pos, neg = (i, end), (j, k)
            if sorted(hidden[u][1].status for u in pos) != sorted(hidden[u][1].status for u in neg):
                continue
            delta = terms[i] + terms[end] - terms[j] - terms[k]
            if delta < 0:
                pos, neg = neg, pos
            yield abs(delta), pos, neg


def center(hidden, terms, targets, observed, pos, neg):
    """Common fill outside a rectangle. Reduce distance of midpoint to zero."""
    groups = defaultdict(list)
    required = targets.copy()
    for i, (p, a) in enumerate(hidden):
        key = (a.status, p.label)
        if i in pos:
            required[key] -= 1
        if i not in pos + neg:
            groups[key].append(i)
    order = [hashlib.sha256(f"filing-balance-v1/{p.doc}".encode()).digest() for p, a in hidden]
    fixed = set()
    for key, goal in required.items():
        if not 0 <= goal <= len(groups[key]):
            raise ValueError("Unattainable statement rate")
        fixed.update(sorted(groups[key], key=lambda j: order[j])[:goal])
    constant = 2 * observed + sum(terms[j] for j in pos + neg)
    for steps in range(len(hidden)):
        current = constant + 2 * sum(terms[j] for j in fixed)
        changes = []
        for group in groups.values():
            selected, off = {}, {}
            for j in group:
                (selected if j in fixed else off).setdefault(terms[j], j)
            for a, i in selected.items():
                for b, j in off.items():
                    changes.append((abs(current + 2 * (b - a)), i, j))
        if not changes or min(changes)[0] >= abs(current):
            return fixed, steps
        _, i, j = min(changes)
        fixed.remove(i)
        fixed.add(j)
    raise ValueError("No stable common fill")


def conditional(histogram):
    """Likelihood for the coefficient of a sourcing claim in a grant model."""
    if not min(histogram) < 0 < max(histogram):
        raise ValueError("Expected a finite conditional estimate")

    def derivative(b):
        top = max(b * r for r in histogram)
        return -math.fsum(v * r * math.exp(b * r - top) for r, v in histogram.items())

    estimate = brentq(derivative, -80.0, 80.0)
    if not math.isfinite(estimate):
        raise ValueError("Invalid conditional odds")
    return {
        **diagnostics(histogram),
        "odds": math.exp(estimate),
        "log_gain_reversed": diagnostics({-k: v for k, v in histogram.items()})["log_gain"],
    }


def witness(items):
    """Seek a reversal. These are adversarial scenarios, never imputations."""
    items = sorted(items, key=lambda r: r[0].doc)
    if len({p.pair for p, a in items}) != len(items):
        raise ValueError("Expected first filings only")
    den, pi = inclusions(items)
    linked = [(p, a.outcome("neither")) for p, a in items if a.status == "linked"]
    hidden = [(p, a) for p, a in items if a.status != "linked"]

    def coeff(p):
        return p.label * den - pi.get(p.pair, p.label * den)

    observed = sum(coeff(p) * x for p, x in linked)
    terms = [coeff(p) for p, a in hidden]
    base = Counter(p.label for p, x in linked)
    claims = Counter(p.label for p, x in linked if x)
    missing = Counter((a.status, p.label) for p, a in hidden)
    targets = {u: round(n * claims[u[1]] / base[u[1]]) for u, n in missing.items()}
    choices = list(rectangles(hidden, terms))
    if not choices:
        raise ValueError("No four-label alternatives")
    diff, pos, neg = max(choices)
    fixed, steps = center(hidden, terms, targets, observed, pos, neg)
    report = {
        "candidates": len(choices),
        "nonzero": sum(d > 0 for d, _, _ in choices),
        "greatest_gap": diff / den,
        "changes": len(set(pos) ^ set(neg)),
        "centering_steps": steps,
    }
    check = []
    for key, d in (("high", pos), ("low", neg)):
        yes = fixed.union(d)
        by_status = Counter((a.status, p.label) for i, (p, a) in enumerate(hidden) if i in yes)
        if by_status != Counter(targets):
            raise ValueError("Different recovery composition")
        pairs = linked + [(p, int(j in yes)) for j, (p, a) in enumerate(hidden)]
        check.append(
            tuple(
                Counter((getattr(p, attr), p.label) for p, x in pairs if x)
                for attr in ("name", "code")
            )
        )
        cells = Counter((p.label, x) for p, x in pairs)
        table = [[cells[g, x] for x in (0, 1)] for g in (0, 1)]
        spectrum = exact_partition(mobile([(p.name, p.code, p.label, x) for p, x in pairs]))
        report[key] = conditional(spectrum)
        direct = (observed + sum(terms[j] for j in yes)) / den
        if (
            sum(spectrum.values()) != den
            or abs(direct - report[key]["observed_minus_mean"]) > 1e-12
            or report.get("cells", table) != table
        ):
            raise ValueError("Disagreement between derivative and conditional law")
        report["cells"] = table
    if check[0] != check[1] or not report["high"]["odds"] > 1 > report["low"]["odds"]:
        raise ValueError("No reversal preserving the same margins")
    return report
