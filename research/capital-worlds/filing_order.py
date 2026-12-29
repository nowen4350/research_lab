"""Post-score audit of rank, probability distribution and calibration.

No fitted parameter in this module uses List 2 labels. Swapping distributions
uses the entire evaluation set of predictions and is descriptive only.
"""

import numpy as np
from filing_game import binary_fit, optimize
from filing_metrics import loss, score
from filing_predict import Scale, design
from scipy.special import expit

VARIED = (0, 1, 2, 3, 4, 6, 7)


def ranked_loss(y, order, values):
    """Expected loss after a random permutation within each tied score."""
    y, order, values = map(np.asarray, (y, order, values))
    if (
        y.ndim != 1
        or not len(y)
        or order.shape != y.shape
        or values.shape != y.shape
        or not np.isin(y, [0, 1]).all()
        or not np.isfinite(order).all()
        or not ((values >= 0) & (values <= 1)).all()
    ):
        raise ValueError("Invalid ranking")
    index = np.argsort(order)
    _, start, count = np.unique(order[index], return_index=True, return_counts=True)
    yes = np.add.reduceat(y[index].astype(float), start)
    ordered = np.sort(values)
    side = []
    for label in (0, 1):
        side.append(np.add.reduceat(loss(label, ordered), start) / count)
    return (yes @ side[1] + (count - yes) @ side[0]) / len(y)


def exchange(y, game, control):
    aa, ab, ba, bb = (
        ranked_loss(y, a, b)
        for a, b in ((game, game), (game, control), (control, game), (control, control))
    )
    rank = 0.5 * ((bb - ab) + (ba - aa))
    scale = 0.5 * ((bb - ba) + (ab - aa))
    if abs((bb - aa) - (rank + scale)) > 1e-12:
        raise ValueError("Unbalanced order contributions")
    return {
        "game": aa,
        "game_order": ab,
        "control_order": ba,
        "control": bb,
        "gain": bb - aa,
        "ordering": rank,
        "distribution": scale,
    }


def compare(y, game, control, groups):
    """Reassign quantiles afresh on every reduced menu."""
    out = exchange(y, game, control)
    groups = np.asarray(groups)
    values = []
    for group in np.unique(groups):
        keep = groups != group
        values.append(exchange(y[keep], game[keep], control[keep]))
    out["delete"] = {
        k: [min(v[k] for v in values), max(v[k] for v in values)]
        for k in ("ordering", "distribution")
    }
    return out


def inputs(menu, train, hold, key, extra):
    idx = np.concatenate((train, hold))
    split = len(train)
    x = design([menu[i] for i in idx], split, key)
    if extra is not None:
        raw = extra[idx][:, VARIED]
        x = np.column_stack((x, Scale.learn(raw[:split]).apply(raw)))
    return x[:split], x[split:]


def linear(menu, k, g, key, extra, train, hold):
    x, z = inputs(menu, train, hold, key, extra)
    filing = binary_fit(x, (k[train] > 0).astype(float))[0]
    approval = binary_fit(x, g[train], k[train])[0]
    return z @ filing, z @ approval


def adjust(index, y, w):
    """Unpenalized intercept and logit slope on out-of-heading predictions."""
    x = np.column_stack((np.ones(len(index)), index))

    def criterion(b):
        v = x @ b
        value = (w @ np.logaddexp(0.0, v) - v @ y) / w.sum()
        return value, x.T @ (w * expit(v) - y) / w.sum()

    b, _ = optimize(criterion, np.array([0.0, 1.0]))
    if b[1] <= 0:
        raise ValueError("Reversed training calibration")
    return b


def crossfit(menu, k, g, key, extra):
    n = len(k)
    train = np.arange(n)
    heading = np.asarray([m.code[:4] for m in menu[:n]])
    folds = np.unique(heading)
    oof = np.full((2, n), np.nan)
    for code in folds:
        hold = train[heading == code]
        kept = train[heading != code]
        oof[:, hold] = linear(menu, k, g, key, extra, kept, hold)
    if not np.isfinite(oof).all() or not len(folds):
        raise ValueError("Missing development forecast")
    fitted = linear(menu, k, g, key, extra, train, np.arange(n, len(menu)))
    output = {}
    for row, task in enumerate(("file", "grant")):
        y, w = ((k > 0).astype(float), np.ones(n)) if row == 0 else (g, k)
        b = adjust(oof[row], y, w)
        pred = expit(b[0] + b[1] * fitted[row])
        output[task] = (expit(fitted[row]), pred, b.tolist())
    return output, len(folds)


def challenge(train, test, extra, late_file, late_grant):
    menu = train.menu + test.menu
    report = {}
    for vintage, new, base in (
        ("annual", None, {"file": test.products["file"], "grant": test.marks}),
        ("combined", extra, {"file": late_file, "grant": late_grant}),
    ):
        calibrated = {}
        for key in ("activity", "full"):
            calibrated[key], n = crossfit(menu, train.counts, train.grants, key, new)
        report[vintage] = {"folds": n}
        for task in ("file", "grant"):
            mark = task == "grant"
            tail = "_post" if mark and vintage == "annual" else ""
            groups = (
                [a.post.code[:4] for a in test.first] if mark else [m.code[:4] for m in test.menu]
            )
            y = test.y[task]
            game = base[task]["game" + tail]
            opponents = ["activity", "full", "mixture" + tail, "no_proof" + tail, "adverse" + tail]
            if mark:
                opponents.append("both")
            block = {key: compare(y, game, base[task][key], groups) for key in opponents}
            pred = {"game": game}
            coeff = {}
            for key, stats in calibrated.items():
                raw, p, b = stats[task]
                if mark:
                    idx = test.position[test.initial]
                    raw, p = raw[idx], p[idx]
                if not np.allclose(raw, base[task][key], atol=1e-10, rtol=0):
                    raise ValueError("Different statistical forecasts")
                pred[key] = raw
                pred[key + "_adjusted"] = p
                coeff[key] = b
            report[vintage][task] = {
                "exchange": block,
                "calibration": coeff,
                "score": score(y, pred),
            }
    return report


def folds(menu):
    """Deterministic blocks, independent of volumes, postings and outcomes."""
    import hashlib

    heads = [m.code[:4] for m in menu]
    order = sorted(
        set(heads),
        key=lambda c: hashlib.sha256(("filing-calibration-v1/" + c).encode("ascii")).digest(),
    )
    split = {code: j % 5 for j, code in enumerate(order)}
    if len(order) < 5:
        raise ValueError("Need five disjoint groups of headings")
    return np.asarray([split[c] for c in heads])


def fit_pair(x, prior, k, g):
    from filing_game import GAIN, REGIMES, Z, build, entry, estimate
    from filing_private import build as individual
    from filing_private import fit_private

    n = len(k)
    args = (x[:n], prior[:n], k, g)
    rule = REGIMES["game"]
    b, common_starts = estimate(*args, rule)
    common, (dm, _, ds) = build(x, prior, b, rule)
    c, own_starts = fit_private(*args)
    private, (*_, eta, xi) = individual(x, prior, c)
    residual = np.max(
        abs(entry(common.rate, common.success, GAIN, rule.overlap) - common.rate / common.mass)
    )
    if (
        not max(residual, private.error) < 1e-12
        or min(dm.min(), ds.min()) <= 0
        or np.any(abs(eta) >= 40)
        or np.any(abs(xi) >= 27)
    ):
        raise ValueError("Failed fold equilibrium")
    return {
        "game": (common, np.broadcast_to(Z, common.rate.shape)),
        "private": (private.states, private.high),
    }, {"game": common_starts, "private": own_starts, "residual": max(residual, private.error)}


def calibration_inputs(train):
    """Each validation fold enters only through its market features and earlier arrivals."""
    from filing_pool import arrive
    from filing_posts import calendar

    keys = ("activity", "full", "game", "private")
    menu = train.menu
    posts = train.first
    out = {
        "file": {key: np.full(len(menu), np.nan) for key in keys},
        "grant": {key: np.full(len(posts), np.nan) for key in keys},
    }
    details = []
    code_fold = folds(menu)
    positions = train.position[train.initial]
    for j in range(5):
        keep = np.flatnonzero(code_fold != j)
        hold = np.flatnonzero(code_fold == j)
        order = np.concatenate((keep, hold))
        inverse = np.argsort(order)
        cut = len(keep)
        codes = [menu[i] for i in order]
        x = design(codes, cut, "full")
        p = np.array([m.prior for m in codes])
        k, g = train.counts[keep], train.grants[keep]
        states, diag = fit_pair(x, p, k, g)
        test_rows = np.flatnonzero(code_fold[positions] == j)
        records = [posts[i] for i in test_rows]
        loc = inverse[positions[test_rows]]
        lags = calendar([r for r, idx in zip(posts, positions, strict=True) if code_fold[idx] != j])
        if not (len(lags) == k.sum() and np.all(loc >= cut) and len(test_rows)):
            raise ValueError("Inconsistent fold clock")
        diag.update(products=len(hold), first=len(test_rows))
        details.append(diag)
        for key, (law, high) in states.items():
            out["file"][key][hold] = law.opening()[cut:]
            out["grant"][key][test_rows] = arrive(law, high, loc, records, lags)[1]
        for key in ("activity", "full"):
            u, v = linear(menu, train.counts, train.grants, key, None, keep, hold)
            out["file"][key][hold] = expit(u)
            out["grant"][key][test_rows] = expit(v[loc - cut])
    if not all(np.all((p > 0) & (p < 1)) for table in out.values() for p in table.values()):
        raise ValueError("Missing cross-fit probabilities")
    return out, details


def check_pairs(y, raw, adjusted):
    """Detect arithmetic splitting or merging of theoretical ties."""

    def margins(p):
        return p[y == 1, None] - p[None, y == 0]

    first = margins(raw)
    second = margins(adjusted)
    change = np.sign(second) - np.sign(first)
    moved = change != 0
    span = float(max(abs(first[moved]).max(initial=0), abs(second[moved]).max(initial=0)))
    if not span < 1e-12:
        raise ValueError("Material reversal by monotone calibration")
    return {
        "n": first.size,
        "changed": int(moved.sum()),
        "gap": span,
        "auc_change": change.mean() / 2,
    }


def fair(train, test, private_file, private_grant):
    """Post-score calibration layer for each marginal. No change to the joint law."""
    from filing_metrics import paired
    from scipy.special import logit

    output, details = calibration_inputs(train)
    report = {"splits": details}
    for stage, table in output.items():
        grant = stage == "grant"
        original = test.marks if grant else test.products["file"]
        pred = {
            "game": original["game_post" if grant else "game"],
            "private": private_grant if grant else private_file,
            "activity": original["activity"],
            "full": original["full"],
        }
        summaries = {}
        target = train.y[stage]
        for key, p in table.items():
            b = adjust(logit(p), target, np.ones(len(p)))
            summaries[key] = b.tolist()
            pred[key + "_adjusted"] = expit(b[0] + b[1] * logit(pred[key]))
        groups = (
            {
                "hs4": [r.post.code[:4] for r in test.first],
                "name": [r.post.name for r in test.first],
            }
            if grant
            else {"hs4": [m.code[:4] for m in test.menu]}
        )
        y = test.y[stage]
        report[stage] = {
            "development_out_of_fold": score(target, table),
            "held": score(y, pred),
            "calibration": summaries,
            "pairs": {key: check_pairs(y, pred[key], pred[key + "_adjusted"]) for key in table},
            "above_full": {
                name: paired(y, pred, name + "_adjusted", "full_adjusted", groups)
                for name in ("game", "private")
            },
        }
    return report
