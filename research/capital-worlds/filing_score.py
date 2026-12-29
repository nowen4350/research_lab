"""Opening the two locks and evaluating the predeclared comparisons."""

from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from filing_metrics import paired, score, strict_comparison, subset
from filing_posts import DATES, EARLY, TERMINAL, histories
from filing_predict import conditional

FOCUS = ("rate", "scale", "activity", "full", "mixture", "game")
MARKS = ("rate", "scale", "full", "time", "both", "mixture_post", "game_post")


@dataclass
class Sample:
    n: int
    menu: list
    records: list
    rows: list
    products: dict
    decisions: dict
    y: dict
    initial: np.ndarray
    position: np.ndarray
    counts: np.ndarray
    grants: np.ndarray
    by_code: dict

    @property
    def first(self):
        return [r for r in self.rows if r.initial]

    @property
    def marks(self):
        return {
            k: v[self.initial]
            for k, v in self.decisions.items()
            if k not in {"docs", "high_silent", "high_post"}
        }


def collect(n, menu, records, plan, sealed):
    rows = histories(records, menu, n)
    positions = plan.positions(rows)
    selection = slice(0, plan.split) if n == 1 else slice(plan.split, None)
    if [m.code for m in menu] != plan.codes[selection]:
        raise ValueError("Eligibility order changed")
    local = positions - (0 if n == 1 else plan.split)
    initial = np.array([r.initial for r in rows])
    labels = np.array([r.post.label for r in rows])
    early = np.array([r.age < EARLY for r in rows])
    counts = np.bincount(local[initial], minlength=len(menu))
    grants = np.bincount(local[initial & (labels == 1)], minlength=len(menu))
    y = {
        "file": (counts > 0).astype(int),
        "grant": labels[initial],
        "any": (grants > 0).astype(int),
        "docs": labels,
        "early": (np.bincount(local[early], minlength=len(menu)) > 0).astype(int),
    }
    products = {
        task: {k: v[selection] for k, v in entries.items()} for task, entries in plan.static.items()
    }
    decisions = conditional(plan, rows)
    if sealed is not None and (
        decisions.keys() != sealed.keys()
        or any(not np.array_equal(decisions[k], v) for k, v in sealed.items())
    ):
        raise ValueError("Using outcomes changed a forecast")
    by_code = defaultdict(list)
    for r in rows:
        by_code[r.post.code].append(r)
    return Sample(
        n,
        menu,
        records,
        rows,
        products,
        decisions,
        y,
        initial,
        local,
        counts,
        grants,
        dict(by_code),
    )


def audit(sample):
    records, rows = sample.records, sample.rows
    codes = {v.code for v in sample.menu}
    eligible = {c[:8] for c in codes}
    first = sample.first
    pairs = defaultdict(list)
    for r in rows:
        pairs[r.post.pair].append(r.post.label)
    names = Counter(r.post.name for r in rows)
    outside = [r for r in records if r.code not in codes]
    eight = [r for r in records if r.code[:8] in eligible]
    window = DATES[sample.n]
    if not set(r.status for r in records) <= TERMINAL.keys():
        raise ValueError("Audit nonterminal decisions before scoring")
    return {
        "eligible_8": len(eligible),
        "eligible_10": len(codes),
        "china_2017": sum(m.china for m in sample.menu),
        "cards_2017": sum(m.cards for m in sample.menu),
        "positive": sum(m.china > 0 for m in sample.menu),
        "changed": sum(m.changed for m in sample.menu),
        "no_quantity": sum(m.no_quantity for m in sample.menu),
        "all": dict(Counter(r.status for r in records)),
        "range": [records[0].day.isoformat(), records[-1].day.isoformat()],
        "late": sum(r.day > window[1] for r in records),
        "rows_8": len(eight),
        "filed_8": len({r.code[:8] for r in eight}),
        "rows_10": len(rows),
        "filed_10": len(sample.by_code),
        "outside": dict(Counter(r.status for r in outside)),
        "bad_codes": len({r.code for r in outside}),
        "unparseable": sum(not (len(r.code) == 10 and r.code.isdigit()) for r in records),
        "names": len(names),
        "name_missing": sum(r.name.startswith("<unnamed") for r in records),
        "first": len(first),
        "matched_late": sum(r.lag > 0 for r in rows),
        "first_late": sum(r.lag > 0 for r in first),
        "first_rival": sum(r.rivals > 0 for r in first),
        "first_own": sum(r.own_other > 0 for r in first),
        "early_first": sum(r.age < EARLY for r in first),
        "repeat_pairs": sum(len(v) > 1 for v in pairs.values()),
        "mixed_pairs": sum(0 < sum(v) < len(v) for v in pairs.values()),
        "any_pair": sum(any(v) for v in pairs.values()),
        "multi_name": int((sample.counts > 1).sum()),
        "mixed_names": int(((sample.grants > 0) & (sample.grants < sample.counts)).sum()),
        "any_doc": sum(any(r.post.label for r in v) for v in sample.by_code.values()),
        "mixed_doc": sum(len({r.post.label for r in v}) > 1 for v in sample.by_code.values()),
        "top_name": max(names.values()),
        "top_code": max(map(len, sample.by_code.values())),
        "top_pair": max(map(len, pairs.values())),
        "top_names_5": sum(v for k, v in names.most_common(5)),
    }


def line_fallback(sample):
    """Roll up suffix predictions with an independence assumption. Vary label match."""
    codes = sorted({m.code[:8] for m in sample.menu})
    idx = {c: i for i, c in enumerate(codes)}
    indices = np.array([idx[m.code[:8]] for m in sample.menu])
    pred = {}
    for name, probabilities in sample.products["file"].items():
        survival = np.ones(len(codes))
        np.multiply.at(survival, indices, 1 - probabilities)
        pred[name] = 1 - survival
    tight = {c[:8] for c in sample.by_code}
    loose = {r.code[:8] for r in sample.records}
    return {
        "valid_suffix": score([int(c in tight) for c in codes], pred),
        "literal_prefix": score([int(c in loose) for c in codes], pred),
    }


def results(sample):
    output = {
        stage: score(sample.y[stage], sample.products[stage]) for stage in ("file", "early", "any")
    }
    output["grant"] = score(sample.y["grant"], sample.marks)
    docs = {k: v for k, v in sample.decisions.items() if k in (*MARKS, "docs", "game_silent")}
    output["docs"] = score(sample.y["docs"], docs)
    return output


def comparisons(test):
    filing = {"hs4": [m.code[:4] for m in test.menu], "hs2": [m.code[:2] for m in test.menu]}
    marks = {
        "hs4": [r.post.code[:4] for r in test.first],
        "hs2": [r.post.code[:2] for r in test.first],
        "name": [r.post.name for r in test.first],
    }
    files = strict_comparison(
        test.y["file"], test.products["file"], "game", "full", "mixture", filing
    )
    grant = strict_comparison(
        test.y["grant"], test.marks, "game_post", "both", "mixture_post", marks
    )
    delta = {}
    for stage, keys in {
        "file": ["activity", "quadratic", "adverse", "no_proof", "separate", "shared", "pooled"],
        "early": ["full", "activity"],
        "any": ["full"],
    }.items():
        delta[stage] = {
            k: paired(test.y[stage], test.products[stage], "game", k, filing) for k in keys
        }
    delta["grant"] = {
        a + "-" + b: paired(test.y["grant"], test.marks, a, b, marks)
        for a, b in (
            ("game_post", "rate"),
            ("game_post", "game"),
            ("game_post", "game_silent"),
            ("game_post", "no_proof_post"),
            ("both", "own"),
            ("both", "rivals"),
            ("rivals", "time"),
            ("own", "time"),
        )
    }
    return {
        "file": files,
        "grant": grant,
        "joint": files["useful"] and grant["useful"],
        "delta": delta,
    }


def restrictions(training, test):
    hs2 = {m.code[:2] for m in training.menu}
    hs4 = {m.code[:4] for m in training.menu}
    hs6 = {m.code[:6] for m in training.menu}
    names = {r.post.name for r in training.rows}
    big = Counter(m.code[:2] for m in test.menu).most_common(1)[0][0]
    cases = {
        "positive": [m.china > 0 for m in test.menu],
        "stable": [not m.changed for m in test.menu],
        "quantity": [not m.no_quantity for m in test.menu],
        "unseen6": [m.code[:6] not in hs6 for m in test.menu],
        "unseen4": [m.code[:4] not in hs4 for m in test.menu],
        "unseen2": [m.code[:2] not in hs2 for m in test.menu],
        "largest": [m.code[:2] == big for m in test.menu],
        "rest": [m.code[:2] != big for m in test.menu],
    }
    a = test.first
    hold = test.position[test.initial]
    cases_mark = {k: np.array(v)[hold] for k, v in cases.items()}
    cases_mark.update(
        {
            "new_name": [r.post.name not in names for r in a],
            "new_both": [r.post.name not in names and r.post.code[:4] not in hs4 for r in a],
            "by_close": [r.lag <= 0 for r in a],
            "after_close": [r.lag > 0 for r in a],
            "rivals": [r.rivals > 0 for r in a],
            "alone": [r.rivals == 0 for r in a],
            "previous_own": [r.own_other > 0 for r in a],
        }
    )
    return {
        "largest_chapter": big,
        "file": {
            k: subset(test.y["file"], test.products["file"], mask, FOCUS)
            for k, mask in cases.items()
        },
        "grant": {
            k: subset(test.y["grant"], test.marks, mask, (*MARKS, "game_silent"))
            for k, mask in cases_mark.items()
        },
    }


def prediction_record(training, test, plan, checks):
    return {
        "trade": checks,
        "audit": {"development": audit(training), "held": audit(test)},
        "fields": ["log_loss", "brier", "predicted_rate", "auc"],
        "development": results(training),
        "held": results(test),
        "comparisons": comparisons(test),
        "subsets": restrictions(training, test),
        "eight": line_fallback(test),
        "fitting": {
            "starts": {k: v for k, v in plan.diagnostics.items() if k.startswith("state/")},
            "equilibrium": {k: v for k, v in plan.diagnostics.items() if k.startswith("residual/")},
            "largest_binary_gradient": max(
                v["max_gradient"] for v in plan.diagnostics.values() if isinstance(v, dict)
            ),
            "columns": plan.features.shape[1],
            "statistical_shifts": plan.params["state/mixture"][-2:].tolist(),
        },
    }


def challenges(root, train, test, plan):
    from filing_applicants import applicants
    from filing_competition import binary_alternatives
    from filing_diagnostics import diagnostics, information
    from filing_identification import analyze
    from filing_landmarks import landmarks
    from filing_publication import notices, publication
    from filing_vintages import check as late_controls

    batches = notices(root)
    return {
        "diagnostics": diagnostics(train, test),
        "clocks": {str(s.n): information(plan, s) for s in (train, test)},
        "landmarks": landmarks(plan, train, test),
        "competition": binary_alternatives(plan, train, test),
        "equivalence": analyze(plan, test),
        "publication": publication(root, {1: train, 2: test}, batches),
        "applicants": applicants(plan, train, test, batches),
        "vintages": late_controls(root, train, test),
    }


def evaluate(root, menus, checks, records, plan, probabilities):
    from filing_claim_score import evaluate_claims
    from filing_pool_score import evaluate_pool
    from filing_repeat_score import evaluate_replication

    train = collect(1, menus[1], records[1], plan, None)
    test = collect(2, menus[2], records[2], plan, probabilities)
    answers, linked, initial = evaluate_claims(root, plan, train, test, records)
    repetition, extra = evaluate_replication(root, train, test, linked)
    return {
        "forecast": prediction_record(train, test, plan, checks),
        "challenges": challenges(root, train, test, plan),
        "answers": answers,
        "repetition": repetition,
        "pooling": evaluate_pool(root, plan, {1: train, 2: test}, initial, extra),
    }
