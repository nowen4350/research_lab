"""Resolution checks, raw ranks and missing-data bounds for the form study."""

from collections import Counter
from dataclasses import replace

import numpy as np
from filing_claims import LOCK, generate
from filing_forms import TARGETS, read_forms
from filing_lock import require
from filing_metrics import auc, loss, paired, score
from scipy.stats import rankdata


def auc_bounds(y, signal, known):
    """All missing binary assignments, via extreme rank sums at each count."""
    ranks = rankdata(signal)
    scores = np.sort(ranks[~known])
    fixed = ranks[known][y == 1].sum()
    positive = int(y.sum()) + np.arange(len(scores) + 1)
    valid = (positive > 0) & (positive < len(signal))
    if not valid.any():
        return None
    count = positive[valid]
    bounds = []
    for values in (scores, scores[::-1]):
        sums = fixed + np.r_[0.0, np.cumsum(values)][valid]
        bounds.append((sums - count * (count + 1) / 2) / (count * (len(signal) - count)))
    return [bounds[0].min(), bounds[1].max()]


def difference_bounds(y, first, second, known):
    """Positive favors 'first'. Only the missing outcomes vary."""
    fixed = (loss(y, second[known]) - loss(y, first[known])).sum()
    alt = np.array([loss(i, second[~known]) - loss(i, first[~known]) for i in (0, 1)])
    return [(fixed + which(alt, axis=0).sum()) / len(first) for which in (np.min, np.max)]


def grouped_rank(y, signal, labels):
    pairs = 0
    wins = 0.0
    count = 0
    labels = np.asarray(labels)
    for group in np.unique(labels):
        keep = labels == group
        wins_at = auc(y[keep], signal[keep])
        if wins_at is not None:
            yes = int(y[keep].sum())
            size = yes * (int(keep.sum()) - yes)
            wins += wins_at * size
            pairs += size
            count += 1
    return {"groups": count, "pairs": pairs, "auc": wins / pairs if pairs else None}


def coverage(selected, answers, dispositions):
    if [row.post.doc for row in selected] != [a.doc for a in answers]:
        raise ValueError("Attachment ordering")
    counts = Counter(a.status for a in answers)
    use = [row for a, row in zip(answers, selected, strict=True) if a.status == "linked"]
    grants = {r.doc: r.label for r in dispositions}
    return {
        "selected": len(answers),
        "status": dict(counts),
        "selected_grants": sum(grants[r.post.doc] for r in selected),
        "linked_grants": sum(grants[r.post.doc] for r in use),
        "names": len({r.post.name for r in use}),
        "codes": len({r.post.code for r in use}),
        "responses": {
            f"{us}{third}": sum(
                a.domestic == us and a.third == third and a.status == "linked" for a in answers
            )
            for us in (0, 1)
            for third in (0, 1)
        },
    }


def focus(result, which, target, answers, mask):
    y = np.array([s.outcome(target) for s, k in zip(answers, mask, strict=True) if k])
    pred = {k: v[which] for k, v in result.forecasts[target].items()}
    raw = {k: v[which] for k, v in result.raw.items()}
    if not len(y):
        return {"n": 0}
    table = score(y, {k: v[mask] for k, v in pred.items()})
    table["raw_auc"] = {k: auc(y, v[mask]) for k, v in raw.items()}
    return table


def claim_results(result, selected, answers, decisions, known_names):
    held = slice(result.split, None)
    use = np.array([a.status == "linked" for a in answers])
    extended = np.array([a.status in {"linked", "code"} for a in answers])
    primary = "neither"
    table = {k: focus(result, held, k, answers, use) for k in TARGETS}
    y = np.array([a.outcome(primary) for a in answers if a.status == "linked"])
    raw = result.raw["updated"][held]
    all_pred = {k: v[held] for k, v in result.forecasts[primary].items()}
    groups = {
        "hs4": np.array([r.post.code[:4] for r in selected])[use],
        "name": np.array([r.post.name for r in selected])[use],
    }
    codes = np.array([r.post.code for r in selected])[use]
    pred = {k: v[use] for k, v in all_pred.items()}
    minority = min(int(y.sum()), len(y) - int(y.sum()))
    out = {
        "targets": table,
        "looser": focus(result, held, primary, answers, extended),
        "unseen_name": focus(
            result,
            held,
            primary,
            answers,
            use & np.array([r.post.name not in known_names for r in selected]),
        ),
        "missing_bounds": {
            "rate": [y.sum() / len(use), (y.sum() + sum(~use)) / len(use)],
            "auc": auc_bounds(y, raw, use),
            "gain": difference_bounds(y, all_pred["augmented"], all_pred["control"], use),
            "gain_free": difference_bounds(y, all_pred["augmented_free"], all_pred["control"], use),
        },
        "enough": bool(len(y) >= 30 and minority > 0),
        "useful": False,
    }
    if not len(y):
        return out
    out["ranks"] = {
        "within_heading": grouped_rank(y, raw[use], groups["hs4"]),
        "within_code": grouped_rank(y, raw[use], codes),
    }
    out["gains"] = {
        a: paired(y, pred, a, b, groups)
        for a, b in (
            ("augmented", "control"),
            ("augmented_free", "control"),
            ("updated", "rate"),
            ("updated_free", "rate"),
        )
    }
    delta = out["gains"]["augmented"]
    out["useful"] = bool(
        out["enough"]
        and delta["gain"] >= 0.01
        and min(delta["hs4"].get("delete", [-1])) > 0
        and table[primary]["raw_auc"]["updated"] > 0.5
    )
    observed = {r.doc: r.label for r in decisions}
    grants = np.array([observed[r.post.doc] for r in selected])[use]
    claim = result.response
    grant_predictions = {
        "control": claim["control"][held][use],
        "plus_answer": np.where(y, claim["1"][held][use], claim["0"][held][use]),
    }
    out["reverse"] = {
        "approval": score(grants, grant_predictions),
        "difference": paired(grants, grant_predictions, "plus_answer", "control", groups),
        "counts": [[int((y == i).sum()), int(grants[y == i].sum())] for i in (0, 1)],
    }
    return out


def summary(result, selected_train, selected_test, answers_train, answers_test, records):
    from filing_selection import analyze_claims

    use = np.array([a.status == "linked" for a in answers_train])
    development = {
        k: focus(result, slice(None, result.split), k, answers_train, use) for k in TARGETS
    }
    held = claim_results(
        result, selected_test, answers_test, records[2], {r.name for r in records[1]}
    )
    a = development["neither"]
    held["enough"] = bool(held["enough"] and a["n"] >= 30 and 0 < a["yes"] < a["n"])
    held["useful"] = bool(held["useful"] and held["enough"])
    return {
        "coverage": {
            "development": coverage(selected_train, answers_train, records[1]),
            "held": coverage(selected_test, answers_test, records[2]),
        },
        "development": development,
        "held": held,
        "selection": {
            "development": analyze_claims(selected_train, answers_train, records[1]),
            "held": analyze_claims(selected_test, answers_test, records[2]),
        },
        "coefficients": {
            k: v["beta"][-1]
            for k, v in result.fitted.items()
            if k.startswith("neither/") and k.split("/")[1] not in {"scale", "control", "rate"}
        },
        "approval_log_odds": result.fitted["claim"]["beta"][-1],
        "max_gradient": max(v["gradient"] for v in result.fitted.values()),
    }


def evaluate_claims(root, plan, train, test, records):
    from filing_forms import selection
    from filing_measurement import linked, literal

    blind = [replace(a, post=replace(a.post, status=None)) for a in test.rows]
    result, record, first, second, answers = generate(root, train.rows, blind, plan)
    require(LOCK, record)
    other = read_forms(root, 2, second)
    report = summary(result, first, second, answers, other, records)
    report["literal"] = {
        "development": literal(plan, train, first, answers),
        "held": literal(plan, test, second, other),
    }
    initial = {1: (first, answers), 2: (selection(root, 2, test.rows), other)}
    return report, [*linked(first, answers), *linked(second, other)], initial
