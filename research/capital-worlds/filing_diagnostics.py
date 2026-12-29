"""Post-score challenges on status data. No refit on held decisions."""

from collections import Counter, defaultdict
from itertools import groupby
from math import comb

import numpy as np
from filing_metrics import auc, cluster, loss, score


def hypergeom(total, marked, success):
    """Conditional on group size, feature count and total first decisions granted."""
    if not 0 <= min(marked, success) <= max(marked, success) <= total:
        raise ValueError("Invalid margins")
    return np.array(
        [
            comb(marked, j) * comb(total - marked, success - j) / comb(total, success)
            for j in range(min(marked, success) + 1)
        ]
    )


def randomization(rows, event):
    """Exact convolution of independent conditional hypergeometrics by code."""
    distribution = np.array([1.0])
    observed = used = groups = with_feature = granted = 0
    for _, block in groupby(sorted(rows, key=lambda r: r.post.code), key=lambda r: r.post.code):
        section = list(block)
        n = len(section)
        k = sum(event(r) for r in section)
        g = sum(r.post.label for r in section)
        if 0 < g < n and 0 < k < n:
            observed += sum(r.post.label for r in section if event(r))
            groups += 1
            used += n
            granted += g
            with_feature += k
            distribution = np.convolve(distribution, hypergeom(n, k, g))
    if not np.isclose(distribution.sum(), 1, rtol=0, atol=1e-12):
        raise ValueError("Missing randomization mass")
    support = np.arange(len(distribution))
    expected = distribution @ support
    extreme = abs(support - expected) >= abs(observed - expected) - 1e-10
    return {
        "groups": groups,
        "rows": used,
        "granted": granted,
        "feature": with_feature,
        "observed": observed,
        "expected": expected,
        "sd": np.sqrt(distribution @ (support - expected) ** 2),
        "two_sided": min(1.0, distribution[extreme].sum()) if groups else None,
    }


def within_code(sample):
    tests = {
        "rival": lambda r: r.rivals > 0,
        "own": lambda r: r.own_other > 0,
        "late": lambda r: r.lag > 0,
    }
    first_name = {}
    for row in sample.first:
        first_name.setdefault(row.post.name, row)
    cases = {
        "all": sample.first,
        "by_close": [r for r in sample.first if r.lag <= 0],
        "one_per_name": list(first_name.values()),
    }
    return {
        k: {key: randomization(rows, f) for key, f in tests.items()} for k, rows in cases.items()
    }


def collapsed(sample):
    """Vary the within-name treatment of repeated docs and heavy applicants."""
    records = defaultdict(list)
    for r in sample.rows:
        records[r.post.pair].append(r.post.label)
    pairs = [records[r.post.pair] for r in sample.first]
    y = sample.y["grant"]
    marks = sample.marks
    keys = ("game_post", "game_silent", "both", "rate", "activity", "mixture_post")
    variants = {
        "first": y,
        "last": np.array([v[-1] for v in pairs]),
        "any": np.array([max(v) for v in pairs]),
        "all": np.array([min(v) for v in pairs]),
    }
    scores = {
        k: score(values, {model: marks[model] for model in keys}) for k, values in variants.items()
    }
    random = np.array([np.mean(v) for v in pairs])
    scores["uniform_document"] = {
        "weight": random.mean(),
        "log_loss": {k: loss(random, marks[k]).mean() for k in keys},
    }
    weights = Counter(r.post.name for r in sample.rows)
    docs = sample.decisions
    high = {k for k, _ in weights.most_common(5)}
    after = np.array([r.post.name not in high for r in sample.rows])
    scores["documents_without_top5"] = score(
        sample.y["docs"][after], {k: docs[k][after] for k in keys + ("docs",)}
    )
    same_date = defaultdict(list)
    for r in sample.rows:
        same_date[(r.post.pair, r.post.day)].append(r.post.label)
    tied = [same_date[(r.post.pair, r.post.day)] for r in sample.first]
    lo = np.array([min(v) for v in tied])
    hi = np.array([max(v) for v in tied])

    def difference(chosen):
        return loss(chosen, marks["both"]) - loss(chosen, marks["game_post"])

    low, upper = difference(lo), difference(hi)
    scores["tie_bounds"] = {
        "ties": sum(len(v) > 1 for v in tied),
        "disagree": int((lo != hi).sum()),
        "range": [np.minimum(low, upper).mean(), np.maximum(low, upper).mean()],
    }
    return scores


def additions(cost, slots):
    """Extreme change from any subset of at most 'slots' extra positive codes."""
    ranked = np.sort(cost)
    if slots == 0:
        return np.zeros(2)
    return np.array([np.minimum(ranked[:slots], 0).sum(), np.maximum(ranked[-slots:], 0).sum()])


def ambiguity(sample):
    """The records do not tell us how to reassign every orphan suffix."""
    n = len(sample.menu)
    y = sample.y["file"]

    def difference(outcome):
        return loss(outcome, sample.products["file"]["full"]) - loss(
            outcome, sample.products["file"]["game"]
        )

    current = difference(y).sum()
    change = difference(1) - difference(0)
    suffixes = {m.code for m in sample.menu}
    lines = np.array([m.code[:8] for m in sample.menu])
    missing = Counter(r.code[:8] for r in sample.records if r.code not in suffixes)
    silent = y == 0
    bounded = np.zeros(2)
    repairs = 0
    for line in set(lines):
        candidates = change[silent & (lines == line)]
        bounded += additions(candidates, missing[line])
        repairs += min(len(candidates), missing[line])
    path = (current + np.cumsum(np.minimum(0, np.sort(change[silent])))) / n

    def switch(target):
        candidates = np.flatnonzero(path < target)
        return int(candidates[0]) + 1 if len(candidates) else None

    budgets = {"all_unmatched": sum(missing.values())}
    if sample.n == 2:
        budgets["interim_gap"] = 51
    return {
        "suffix_repairs": repairs,
        "within_line": (current + bounded) / n,
        "missing_budget": {
            k: (current + additions(change[silent], amount)) / n for k, amount in budgets.items()
        },
        "min_extra_below_threshold": switch(0.01),
        "min_extra_sign_change": switch(0.0),
    }


def claim_status(sample):
    """Selection bounds for a uniform first mark at each code with a post."""
    share = np.divide(
        sample.grants, sample.counts, out=np.zeros(len(sample.menu)), where=sample.counts > 0
    )
    priors = np.array([m.prior for m in sample.menu])
    estimates = {}
    for name, mask in {
        "all": np.ones(len(share), bool),
        "above_median": priors > np.median(priors),
        "remainder": priors <= np.median(priors),
    }.items():
        filed = sample.counts[mask] > 0
        observed = share[mask]
        estimates[name] = {
            "n": int(mask.sum()),
            "posted": int(filed.sum()),
            "conditional": observed[filed].mean(),
            "bounds": [observed.mean(), observed.mean() + (~filed).mean()],
        }
    a, b = estimates["above_median"]["bounds"], estimates["remainder"]["bounds"]
    estimates["difference"] = [a[0] - b[1], a[1] - b[0]]
    return estimates


def activity(sample):
    """Is the win just where imports are active? Compare ranks inside headings."""
    y = sample.y["file"]
    fields = {
        "china": np.array([m.china for m in sample.menu]),
        "cards": np.array([m.cards for m in sample.menu]),
        "districts": np.array([m.ports for m in sample.menu]),
        "prior": np.array([m.prior for m in sample.menu]),
        "game": sample.products["file"]["game"],
        "activity": sample.products["file"]["activity"],
        "full": sample.products["file"]["full"],
    }
    from filing_claim_score import grouped_rank

    heading = [m.code[:4] for m in sample.menu]
    ranks = {
        k: {"all": auc(y, v), "inside": grouped_rank(y, v, heading)} for k, v in fields.items()
    }
    mark = sample.marks
    advantages = {}
    for k in ("game_post", "both", "activity", "mixture_post"):
        diff = loss(sample.y["grant"], mark["rate"]) - loss(sample.y["grant"], mark[k])
        advantages[k] = cluster(diff, [r.post.code for r in sample.first], resample=False)
    return {"ranks": ranks, "approval_over_rate": advantages}


def diagnostics(training, test):
    return {
        "exchangeability": {"development": within_code(training), "held": within_code(test)},
        "repeats": collapsed(test),
        "code_ambiguity": ambiguity(test),
        "selection_bounds": claim_status(test),
        "activity": activity(test),
    }


def information(plan, sample):
    """Vary what history could be seen. Hindsight rows are explicitly separated."""
    from datetime import date

    from filing_posts import calendar, earlier

    y = sample.y["grant"]
    rows = sample.first
    position = plan.positions(rows)
    game = plan.states["game"]
    observed = sample.marks
    ages = np.array([r.age for r in rows])
    lag = np.array([r.lag for r in rows])
    rivals = np.array([r.rivals for r in rows])
    ontime = Counter(r.post.code for r in rows if r.lag <= 0)
    capped = np.array([r.rivals if r.lag <= 0 else ontime[r.post.code] for r in rows])
    by_code = Counter(r.post.code for r in rows)
    hindsight = np.array([by_code[r.post.code] - 1 for r in rows])
    original = np.array([earlier(plan.lags, r.lag) for r in rows])
    own = calendar(rows)
    own_clock = np.array([earlier(own, r.lag) for r in rows])
    cases = {
        "censor_at_close": (np.minimum(original, earlier(plan.lags, 1)), capped),
        "uniform": (np.clip(ages / (ages - lag + 1), 0, 1), rivals),
        "retrospective_own_clock": (own_clock, rivals),
        "retrospective_all_names": (np.ones(len(rows)), hindsight),
    }
    pred = {k: observed[k] for k in ("game", "game_post", "game_silent", "both", "rate")}
    for key, (tau, count) in cases.items():
        weight = game.posterior(position, tau, count, arrival=True)
        pred[key] = np.sum(weight * game.success[position], axis=1)
    first_notice = {1: date(2018, 12, 28), 2: date(2019, 7, 31)}[sample.n]
    mask = np.array([r.post.day < first_notice for r in rows])
    return {
        "all": score(y, pred),
        "before_first_publication": score(y[mask], {k: v[mask] for k, v in pred.items()}),
        "posted_at_or_after_first_publication": sum(
            r.post.day >= first_notice for r in sample.rows
        ),
        "appearing_by_close": len(ontime),
        "earlier_names_by_close": sum(capped > 0),
        "share_by_close": float((lag <= 0).mean()),
        "calendar_gap": max(
            abs(earlier(plan.lags, t) - earlier(own, t)) for t in set(plan.lags + own)
        ),
        "visible_counts": {
            "by_close": [int(((lag <= 0) & (rivals > 0)).sum()), int((lag <= 0).sum())],
            "after_close": [int(((lag > 0) & (rivals > 0)).sum()), int((lag > 0).sum())],
        },
    }
