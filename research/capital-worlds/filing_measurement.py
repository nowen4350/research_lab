"""Stress the meaning of a statement and the variation left by conditioning."""

from collections import Counter

import numpy as np
from filing_applicants import alias
from filing_game import PROOF, Z
from filing_metrics import score
from filing_predict import conditional
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import binom


def cycle_support(edges):
    """Edges that can change while preserving both applicant and code totals.

    Orient each positive edge applicant -> code and each zero edge code ->
    applicant. Differences between assignments with equal margins are balanced
    subgraphs. They decompose into directed cycles. Conversely flipping one
    directed cycle preserves both margins. Parallel edges are distinguishable.
    """
    if not edges or any(x not in (0, 1) for _, _, x in edges):
        raise ValueError("Expected at least one binary assignment")
    names = sorted({a for a, _, _ in edges})
    products = sorted({b for _, b, _ in edges})
    left = {a: i for i, a in enumerate(names)}
    right = {b: i + len(names) for i, b in enumerate(products)}
    start = np.array([left[a] if x else right[b] for a, b, x in edges])
    end = np.array([right[b] if x else left[a] for a, b, x in edges])
    size = len(names) + len(products)
    graph = csr_matrix((np.ones(len(edges)), (start, end)), shape=(size, size))
    _, component = connected_components(graph, directed=True, connection="strong")
    return component[start] == component[end]


def flexibility(rows):
    """Count mutable answers, not independent observations."""

    def support(width, identify):
        edges = [(identify(p.name), p.code[:width], x) for p, x in rows]
        return {
            "names": len({a for a, _, _ in edges}),
            "codes": len({b for _, b, _ in edges}),
            "mutable": int(cycle_support(edges).sum()),
        }

    def keep(name):
        return name

    if not rows:
        return {"n": 0}
    return {
        "n": len(rows),
        "ten": support(10, keep),
        "alias": support(10, alias),
        "four": support(4, keep),
    }


def common_claims(counts, posterior, verification):
    """Distribution of claim counts if the form reveals proof.

    The common high state is drawn once per code. Conditional on that state
    the number of linked disclosures is binomial with the given success rate.
    """
    mass = np.ones(1)
    for n, q in zip(counts, posterior, strict=True):
        if n < 1 or q < -1e-12 or q > 1 + 1e-12:
            raise ValueError("Invalid mixture")
        p = np.clip(q, 0.0, 1.0)
        local = p * binom.pmf(np.arange(n + 1), n, verification)
        local[0] += 1 - p
        mass = np.convolve(mass, local)
    if not np.isclose(mass.sum(), 1, atol=1e-11, rtol=0):
        raise ValueError("Lost claim probability")
    return mass


def linked(selected, answers):
    if [a.doc for a in answers] != [r.post.doc for r in selected]:
        raise ValueError("Misaligned claims")
    return [
        (r.post, a.outcome("neither"))
        for r, a in zip(selected, answers, strict=True)
        if a.status == "linked"
    ]


def literal(plan, sample, selected, answers):
    """Post-score measurement challenges. Never used to construct forecasts."""
    pairs = linked(selected, answers)
    if not pairs:
        return {"n": 0}
    rows = [r for r, a in zip(selected, answers, strict=True) if a.status == "linked"]
    y = np.array([x for _, x in pairs])
    labels = {r.doc: r.label for r in sample.records}
    grant = np.array([labels[p.doc] for p, _ in pairs])
    counts = Counter(p.code for p, _ in pairs)
    yes = Counter(p.code for p, x in pairs if x)
    flipped = sum(min(n - yes[c], yes[c]) for c, n in counts.items())
    law = plan.states["game"]
    index = plan.positions(rows)
    pos, k = np.unique(index, return_counts=True)
    offset = 0 if sample.n == 1 else plan.split
    final = sample.counts[pos - offset]
    if np.any(k > final) or not all(r.initial for r in rows):
        raise ValueError("Need a subset of first arrivals")
    q = law.posterior(pos, np.ones(len(pos)), final, arrival=False) @ Z
    verified = PROOF[-1]
    mass = common_claims(k, q, verified)
    weak = law.success[index, 0]
    strong = law.success[index, -1]
    revealed = (strong - (1 - verified) * weak) / verified
    prediction = conditional(plan, rows)
    return {
        "n": len(y),
        "claims": int(y.sum()),
        "codes": len(counts),
        "common_state_conflicts": flipped,
        "expected_if_proof": mass @ np.arange(len(mass)),
        "upper_tail_if_proof": mass[y.sum() :].sum(),
        "conditional_grants": score(
            grant,
            {
                "observed_history": prediction["game_post"],
                "linear": prediction["both"],
                "reveals_state": np.where(y, strong, weak),
                "reveals_proof": np.where(y, revealed, weak),
            },
        ),
        "flexibility": flexibility(pairs),
        "lower_bound": disclosure(plan, sample, pairs),
    }


def high_envelope(q, observed, *, expected_active):
    """A positive statement requires a high state. Any hiding rule is allowed.

    Independence gives a Poisson-binomial diagnostic conditional on counts.
    Separately, use E[I(any statement)/q | K] <= 1 per active product, even
    with selective reading, then Markov across products. This second check
    only needs the one-product conditional law given its own count.
    """
    if not len(q) or np.any(q <= 0) or len(q) != len(observed):
        raise ValueError("Need positive posterior support")
    mass = common_claims(np.ones(len(q), dtype=int), q, 1)
    required = int(observed.sum())
    inverse = np.sort(1 / q[observed])
    return {
        "mean": q.sum(),
        "upper95": int(np.searchsorted(np.cumsum(mass), 0.95)),
        "at_least_observed": min(1.0, mass[required:].sum()),
        "markov": [
            min(1.0, expected_active / v.sum()) if len(v) else 1.0
            for v in (inverse, inverse[:-1], inverse[:-5])
        ],
    }


def disclosure(plan, sample, rows):
    """Observed numbers of positive codes are lower bounds on complete totals."""
    codes = Counter(p.code for p, x in rows if x)
    offset = 0 if sample.n == 1 else plan.split
    active = np.flatnonzero(sample.counts)
    index = active + offset
    k = sample.counts[active]
    mask = np.array([sample.menu[i].code in codes for i in active])
    if int(mask.sum()) != len(codes):
        raise ValueError("Nonparticipant in claims")
    high = {}
    for name in ("game", "separate", "shared", "no_proof", "adverse", "pooled"):
        law = plan.states[name]
        q = law.posterior(index, np.ones(len(k)), k, arrival=False) @ Z
        expected_active = sample.products["file"][name].sum()
        high[name] = high_envelope(q, mask, expected_active=expected_active)
        if name == "game":
            prob = q * (1 - (1 - PROOF[-1]) ** k)
            proved = common_claims(np.ones(len(k), dtype=int), prob, 1)
            marks = common_claims(k, q, PROOF[-1])
    return {
        "active": len(k),
        "reported": len(codes),
        "minimum_statements": sum(codes.values()),
        "high": high,
        "proof": {
            "mean_codes": proved @ np.arange(len(proved)),
            "mean_answers": marks @ np.arange(len(marks)),
            "tail_codes": min(1.0, proved[len(codes) :].sum()),
            "tail_answers": min(1.0, marks[sum(codes.values()) :].sum()),
        },
    }
