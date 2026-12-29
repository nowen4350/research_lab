"""Applicant concentration and a post-score legal scope stress."""

import re
from collections import Counter, defaultdict
from dataclasses import replace
from math import prod

import numpy as np
from filing_game import REGIMES, binary_fit, build, estimate
from filing_metrics import auc, loss, score
from filing_posts import DATES, calendar, earlier, histories, training_counts
from filing_predict import Scale, conditional, design, history_matrix
from scipy.special import expit


def coactivity(training, test):
    """Observed names on the other list, not a census of potential beneficiaries."""
    observed = {a.post.name for a in test.first}
    result = {}
    for key, day in (("opened", DATES[2][0]), ("closed", DATES[2][1]), ("eventual", None)):
        prior = [
            a.post
            for a in training.first
            if day is None or a.post.day < day or (key == "closed" and a.post.day == day)
        ]
        names = {p.name for p in prior}
        table = {"names": len(names), "reappear": len(names & observed)}
        for width in (2, 4, 6):
            by_group = defaultdict(set)
            for post in prior:
                by_group[post.code[:width]].add(post.name)
            active = [len(by_group[m.code[:width]]) for m in test.menu]
            predicted = [a.post for a in test.first if a.post.name in by_group[a.post.code[:width]]]
            table[str(width)] = {
                "exposed": sum(k > 0 for k in active),
                "cross": sum(active),
                "hits": len(predicted),
                "names": len({p.name for p in predicted}),
                "codes": len({p.code for p in predicted}),
                "filing_auc": auc(test.y["file"], np.array(active)),
            }
        result[key] = table
    return result


def single_product(sample):
    """Expected log losses after uniformly retaining one code per active name."""
    counts = Counter(a.post.name for a in sample.first)
    names = defaultdict(set)
    for r in sample.first:
        names[r.post.code].add(r.post.name)
    chance = np.array([1 - prod(1 - 1 / counts[k] for k in names[m.code]) for m in sample.menu])
    distinct = np.array([int(any(counts[k] == 1 for k in names[m.code])) for m in sample.menu])
    pred = {k: sample.products["file"][k] for k in ("game", "mixture", "activity", "full", "scale")}
    return {
        "single_names": sum(v == 1 for v in counts.values()),
        "all_names": len(counts),
        "uniform_one": {
            "expected_positive": chance.sum(),
            "log_loss": {k: loss(chance, v).mean() for k, v in pred.items()},
        },
        "singleton_only": score(distinct, pred),
    }


def alias(name):
    words = re.findall(r"[^\W_]+", name)
    while len(words) > 1 and words[-1] in {
        "ltd",
        "limited",
        "inc",
        "incorporated",
        "llc",
        "corp",
        "corporation",
        "co",
        "company",
        "lp",
    }:
        words.pop()
    return "".join(words) or name


def aliases(plan, test):
    alternative = [replace(r, name=alias(r.name)) for r in test.records]
    rows = histories(alternative, test.menu, 2)
    first = [a for a in rows if a.initial]
    pred = conditional(plan, first)
    y = np.array([a.post.label for a in first])
    return {
        "names": len({a.post.name for a in rows}),
        "decision": score(y, {k: pred[k] for k in ("game_post", "both", "rate", "mixture_post")}),
    }


def partial_only(training, test, blanket):
    """Selection on past publication scope. This refit is retrospective."""
    menu = [m for m in training.menu if m.code not in blanket]
    rows = histories(training.records, menu, 1)
    first = [a for a in rows if a.initial]
    k, g = map(np.array, training_counts(menu, rows))
    split = len(menu)
    all_codes = menu + test.menu
    x = design(all_codes, split, "full")
    prior = np.array([m.prior for m in all_codes])
    rule = REGIMES["game"]
    param, starts = estimate(x[:split], prior[:split], k, g, rule)
    law, _ = build(x, prior, param, rule)
    indexes = {m.code: i for i, m in enumerate(all_codes)}

    def positions(posts):
        return np.array([indexes[a.post.code] for a in posts])

    lag = calendar(rows)
    time = np.array([earlier(lag, r.lag) for r in test.first])
    loc = positions(test.first)
    posterior = law.posterior(loc, time, [r.rivals for r in test.first], arrival=True)
    forecasts = {
        "game_post": (posterior * law.success[loc]).sum(axis=1),
        "game": law.arrival()[loc],
        "rate": np.full(len(loc), g.sum() / k.sum()),
        "original_game": test.marks["game_post"],
        "original_control": test.marks["both"],
    }
    history = history_matrix(first, "both")
    scale = Scale.learn(history)
    train_features = np.column_stack((x[positions(first)], scale.apply(history)))
    test_features = np.column_stack((x[loc], scale.apply(history_matrix(test.first, "both"))))
    beta, _ = binary_fit(train_features, np.array([r.post.label for r in first]))
    forecasts["both"] = expit(test_features @ beta)
    return {
        "retained_codes": len(menu),
        "retained_pairs": int(k.sum()),
        "retained_grants": int(g.sum()),
        "starts": starts,
        "held": score(test.y["grant"], forecasts),
        "filing": score(test.y["file"], {"game": law.opening()[split:]}),
    }


def documents(plan, training, test):
    """Re-estimate each control on all posts with repeated filings included."""
    menus = training.menu + test.menu
    rows = training.rows + test.rows
    index = plan.positions(rows)
    split = len(training.rows)
    models = {}
    for name in ("rate", "scale", "activity", "full", "quadratic", "time", "both", "docs"):
        if name in ("time", "both", "docs"):
            history = history_matrix(rows, name)
            extra = Scale.learn(history[:split]).apply(history)
            x = np.column_stack((plan.features[index], extra))
        else:
            x = design(menus, plan.split, name)[index]
        beta, _ = binary_fit(x[:split], training.y["docs"])
        models[name] = expit(x[split:] @ beta)
    if not np.allclose(models["docs"], test.decisions["docs"], rtol=0, atol=1e-10):
        raise ValueError("Document training changed")
    models["game_post"] = test.decisions["game_post"]
    return {
        key: score(test.y["docs"][keep], {m: p[keep] for m, p in models.items()})
        for key, keep in (("all", slice(None)), ("first", test.initial), ("repeat", ~test.initial))
    }


def applicants(plan, training, test, batches):
    blanket = {
        c
        for key, entries in batches.items()
        if key.startswith("1")
        for whole, codes in entries
        if whole
        for c in codes
    }
    return {
        "prior_filings": coactivity(training, test),
        "one_code": single_product(test),
        "names": aliases(plan, test),
        "without_blanket": partial_only(training, test, blanket),
        "documents": documents(plan, training, test),
    }
