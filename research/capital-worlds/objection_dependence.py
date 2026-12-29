"""Exploratory challenges to calibration, conditional independence and menu persistence.

Reads only already-scored quarters from locked forecasts. The held-count oracle
and margins in the conditional randomization exercise deliberately use outcomes.
"""

from collections import Counter, defaultdict
from datetime import date

from objection_archive import SELLERS
from objection_contrast import oracle
from objection_extension import read as read_extension
from objection_game import MODELS, data
from objection_inputs import old_book, portal_book
from objection_lock import programs, read, require, verify
from objection_score import loss, outcome, r
from objection_tail import panel as tails

DRAWS = 4000


def joint(p):
    """Multiple named objections under independence and the sharp Fréchet bounds."""
    import numpy as np

    if p.ndim != 2 or p.shape[1] != 3 or not np.all((p >= 0) & (p <= 1)):
        raise ValueError("Expected three probabilities")
    a, b, c = p.T
    total = p.sum(axis=1)
    both = a * b + a * c + b * c - 2 * a * b * c
    low = np.maximum.reduce([np.zeros(len(p)), (total - 1) / 2, total - p.min(axis=1) - 1])
    high = np.minimum.reduce([np.ones(len(p)), total / 2, total - p.max(axis=1)])
    if np.any(low > both + 1e-10) or np.any(high < both - 1e-10):
        raise ArithmeticError("Incoherent bounds")
    return {
        "independent_multi": r(both.sum()),
        "independent_all": r((a * b * c).sum()),
        "possible_multi_means": [r(low.sum()), r(high.sum())],
        "possible_all_means": [r(np.maximum(total - 2, 0).sum()), r(p.min(axis=1).sum())],
    }


def conditional(y, keys, seed, draws=DRAWS):
    """Shuffle within groups, independently for each seller, fixing its group totals.

    Given A and B sets of sizes a,b, let K be their hypergeometric intersection.
    At least two act on all K plus the C draws from the symmetric difference
    (size a + b - 2K). No independence between a buyer's many opportunities
    is assumed outside this sharp random placement null.
    """
    import numpy as np

    if len(y) != len(keys) or not len(y) or draws < 1:
        raise ValueError("Bad conditional experiment")
    sizes = defaultdict(lambda: [0, 0, 0, 0])
    for key, (a, b, c) in zip(keys, y, strict=True):
        v = sizes[key]
        v[0] += 1
        v[1] += int(a)
        v[2] += int(b)
        v[3] += int(c)
    rng = np.random.default_rng(seed)
    sims = np.zeros(draws, dtype=int)
    expected = 0.0
    varying = 0
    varying_rows = 0
    for n, a, b, c in sizes.values():
        target = (a * b + a * c + b * c) / n - 2 * a * b * c / n**2
        expected += target
        if sum(0 < k < n for k in (a, b, c)) < 2:
            if abs(round(target) - target) > 1e-8:
                raise ArithmeticError("Degenerate randomization")
            sims += round(target)
            continue
        k = rng.hypergeometric(a, n - a, b, size=draws)
        diff = a + b - 2 * k
        mark = k + rng.hypergeometric(diff, n - diff, c)
        sims += mark
        varying += 1
        varying_rows += n
    observed = int((y.sum(axis=1) >= 2).sum())
    return {
        "cells": len(sizes),
        "two_vary": varying,
        "rows_in_two_vary": varying_rows,
        "expected": r(expected),
        "observed": observed,
        "null_95": [r(q) for q in np.quantile(sims, [0.025, 0.975])],
        "upper_tail": r((1 + int((sims >= observed).sum())) / (draws + 1)),
    }


def diagnostics(rows, y, p, main, baseline):
    import numpy as np

    marks = y.sum(axis=1)
    if len(y) != len(rows):
        raise ValueError("Mismatched menu")
    obs = Counter(int(v) for v in marks)
    groups = {
        "heading": [v.code[:4] for v in rows],
        "product": [v.code for v in rows],
        "buyer_product_month": [(v.buyer, v.code, v.day.month) for v in rows],
        "buyer_product_origin_day": [(v.buyer, v.code, v.origins, v.day) for v in rows],
    }
    comparison = {}
    for k in (main, baseline, "frequency"):
        calibrated = oracle(y, p[k])
        comparison[k] = {
            "raw": joint(p[k]),
            "oracle": joint(calibrated),
        }
    q = {k: oracle(y, v) for k, v in p.items()}
    loss_diff = (loss(y, p[baseline]) - loss(y, p[main])).mean(axis=1)
    signatures = defaultdict(list)
    for i, v in enumerate(rows):
        signatures[v.buyer, v.code, v.origins, v.kg, v.day].append(i)
    z = np.array([loss_diff[ids].mean() for ids in signatures.values()])
    return {
        "calls_by_names": [obs[j] for j in range(4)],
        "named": y.sum(axis=0).astype(int).tolist(),
        "main": main,
        "baseline": baseline,
        "oracle_losses": {k: r(loss(y, v).mean()) for k, v in q.items()},
        "multi": comparison,
        "conditional": {
            k: conditional(y, ids, 1532 + j) for j, (k, ids) in enumerate(groups.items())
        },
        "signatures": len(z),
        "gain_equal_signature": r(z.mean()),
        "gain_raw": r(loss_diff.mean()),
        "gain_oracle": r((loss(y, q[baseline]) - loss(y, q[main])).mean()),
    }


def decisions(rows, y, p, main, base, lookup):
    """Decisions are paired retrospectively, never regressors.

    Exclusion adjudication can turn on other objections and on non-supply
    grounds. Allow any counterfactual, including ones changing co-objections.
    """
    import numpy as np

    menu = [lookup[v.doc] for v in rows]
    if any(e.r != v for e, v in zip(menu, rows, strict=True)):
        raise ValueError("Changed docket")
    if any(
        [int(k in e.unique) for k in SELLERS] != mark.tolist()
        for e, mark in zip(menu, y, strict=True)
    ):
        raise ValueError("Decoding mismatch")
    claims = np.array([bool(x.names) for x in menu])
    resolved = np.array([x.late in {"DENIED", "GRANTED"} for x in menu])
    denial = np.array([x.late == "DENIED" for x in menu])
    if not np.any(resolved):
        raise ValueError("Empty resolved menu")
    effect = claims[resolved] == denial[resolved]
    batches = defaultdict(Counter)
    for e in menu:
        key = min(len(e.unique), 2)
        batches[str(key)][e.late] += 1
    diff = (loss(y, p[base]) - loss(y, p[main])).mean(axis=1)
    csi = np.array([e.r.buyer == "CALIFORNIA STEEL INDUSTRIES INC" for e in menu])
    closed = np.array([e.early != "PENDING-OBJECTION WINDOW OPEN" for e in menu])
    out_checks = {}
    for j, (label, mask) in enumerate(
        [
            ("resolved", resolved),
            ("closed_resolved", resolved & closed),
            ("other", ~csi),
            ("other_closed_resolved", resolved & closed & ~csi),
        ]
    ):
        cells = [
            (r.buyer, r.code, r.origins, r.day) for r, keep in zip(rows, mask, strict=True) if keep
        ]
        out_checks[label] = {"rows": len(cells), **conditional(y[mask], cells, 6691 + j)}
    out = {
        "exact_cell_challenge": out_checks,
        "later_status_by_names_capped_2": {k: dict(v) for k, v in batches.items()},
        "unrestricted_effect_on_denial": [r(effect.mean() - 1), r(effect.mean())],
        "resolved_only_gain": r(diff[resolved].mean()),
        "withdrew": int(sum(e.late == "WITHDRAWN" for e in menu)),
        "open_window_early_status": int(
            sum(e.early == "PENDING-OBJECTION WINDOW OPEN" for e in menu)
        ),
        "cliffs_other_name": int(sum(any("CLIFFS" in k for k in e.names) for e in menu)),
        "by_named_seller": {},
    }
    for j, k in enumerate(SELLERS):
        own = y[:, j] == 1
        only = np.array([e.unique == {k} for e in menu])
        out["by_named_seller"][k] = {
            "events": int(own.sum()),
            "alone": int(only.sum()),
            "denied": int((own & denial).sum()),
            "denied_alone": int((only & denial).sum()),
        }
    return out


def run(root, work, episodes, joint_report=None):
    import numpy as np

    verify(root, work)
    locked = require(work)
    out = {"draws": DRAWS}
    lookup = {x.r.doc: x for x in episodes}
    for name, book in programs(work):
        sample = data(book, name)
        probs = read(work, name, sample, locked[name])
        rows = sample.rows[len(sample.labels) :]
        held = portal_book(work, reveal=True) if name == "portal" else old_book(work, reveal=True)
        y = outcome(held, rows, name)
        p = {k: probs[k][-len(y) :] for k in MODELS}
        result = diagnostics(rows, y, p, "game", "rich")
        if joint_report is not None:
            joint_report[name] = tails(rows, y, p, "game", "rich")
        if name == "portal":
            result["agency"] = decisions(rows, y, p, "game", "rich", lookup)
        out[name] = result
        del sample, held
    panel, p = read_extension(root, work)
    for key in ("Q2", "Q3"):
        sl = panel.cuts()[key]
        rows = panel.rows[sl]
        y = np.array([[int(k in lookup[v.doc].unique) for k in SELLERS] for v in rows], dtype=float)
        predictions = {k: a[sl] for k, a in p.items()}
        result = diagnostics(rows, y, predictions, "reverse", "pivotal")
        if joint_report is not None:
            joint_report[key] = tails(rows, y, predictions, "reverse", "pivotal")
        result["agency"] = decisions(rows, y, predictions, "reverse", "pivotal", lookup)
        if key == "Q3":
            july = np.array(
                [v.buyer == "NLMK PENNSYLVANIA LLC" and v.day == date(2020, 7, 15) for v in rows]
            )
            if july.sum() != 26 or y[july].sum() != 78:
                raise ValueError("Different July litigation cohort")
            result["july"] = {
                "events": y[july].sum(axis=0).astype(int).tolist(),
                "expected": {
                    k: [r(t) for t in v[july].sum(axis=0)]
                    for k, v in predictions.items()
                    if k in ("frequency", "pivotal", "reverse", "ordinary")
                },
                "other_gain": r(
                    (
                        loss(y[~july], predictions["pivotal"][~july])
                        - loss(y[~july], predictions["reverse"][~july])
                    ).mean()
                ),
            }
        out[key] = result
    return out
