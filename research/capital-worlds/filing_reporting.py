"""What survives product and name conditioning, chronology and missing answers?"""

import numpy as np
from filing_measurement import cycle_support
from filing_metrics import cluster, loss, score
from filing_posts import DATES
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from scipy.special import betaln

DRAWS = 3999


def log_probability(n, y, rate):
    return betaln(rate + y, 1 - rate + n - y) - betaln(rate, 1 - rate)


def pooling_bounds(names, codes, observed, rate):
    """Sharp bounds for the log advantage of name pooling over product pooling.

    An unknown answer is one binary variable shared by its name and code.
    A one-hot vector indexes the possible number positive in each group. The
    intercept and slope suffice if at most one answer in the group is missing.
    """
    if not len(observed) or set(observed) - {-1, 0, 1} or not 0 < rate < 1:
        raise ValueError("Invalid prior or answers")
    answers = np.asarray(observed, dtype=int)
    n = len(answers)
    variables = np.flatnonzero(answers < 0)
    param = {i: k for k, i in enumerate(variables)}
    coefficients = [0.0] * len(variables)
    intercept = 0.0
    right = []
    rows = []
    cols = []
    entries = []
    envelopes = {}
    sets = {}
    for level, labels, sign in (("name", names, 1), ("code", codes, -1)):
        if len(labels) != n:
            raise ValueError("Unexpected grouping")
        index = np.unique(labels, return_inverse=True)[1]
        sets[level] = (index, np.bincount(index))
        extremes = np.zeros(2)
        for j in range(int(index.max()) + 1):
            select = np.flatnonzero(index == j)
            positions = [param[i] for i in select if i in param]
            k = len(positions)
            yes = int(np.sum(answers[select] == 1)) + np.arange(k + 1)
            totals = log_probability(len(select), yes, rate)
            gain = totals - yes * np.log(rate) - (len(select) - yes) * np.log1p(-rate)
            extremes += np.array([min(gain), max(gain)])
            if k <= 1:
                intercept += sign * totals[0]
                if k:
                    coefficients[positions[0]] += sign * (totals[1] - totals[0])
                continue
            options = np.arange(k + 1) + len(coefficients)
            coefficients.extend(sign * totals)
            r = len(right)
            right.extend([1.0, 0.0])
            for t, v in enumerate(options):
                rows.extend([r, r + 1])
                cols.extend([v, v])
                entries.extend([1.0, float(t)])
            for v in positions:
                rows.append(r + 1)
                cols.append(v)
                entries.append(-1.0)
        envelopes[level + "_over_base"] = extremes / n
    if not len(variables):
        return {**envelopes, "name_over_code": [intercept / n] * 2}
    matrix = coo_matrix((entries, (rows, cols)), shape=(len(right), len(coefficients))).tocsr()
    limits = LinearConstraint(matrix, right, right) if right else None
    extremes = []
    for orientation in (1, -1):
        fit = milp(
            orientation * np.asarray(coefficients),
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=limits,
            options={"mip_rel_gap": 0.0},
        )
        if not fit.success or fit.mip_gap > 1e-8:
            raise ValueError("Missing-answer optimization unresolved")
        complete = answers.copy()
        complete[variables] = np.rint(fit.x[: len(variables)]).astype(int)
        witness = []
        for index, sizes in sets.values():
            assigned = np.bincount(index, weights=complete)
            witness.append(log_probability(sizes, assigned, rate).sum())
        gain = witness[0] - witness[1]
        if abs(gain - (intercept + orientation * fit.fun)) > 1e-6:
            raise ValueError("Gain does not match witness")
        extremes.append(gain / n)
    return {**envelopes, "name_over_code": extremes}


def exchangeable(y, groups, fixed, base):
    """Permute answers at fixed totals of the alternative grouping."""
    rng = np.random.default_rng(3012018)
    levels = np.unique(groups, return_inverse=True)[1]
    n = np.bincount(levels)
    blocks = np.unique(fixed, return_inverse=True)[1]
    assignment = np.tile(y, (DRAWS + 1, 1))
    mutable = 0
    for j in range(int(blocks.max()) + 1):
        pos = np.flatnonzero(blocks == j)
        if len(np.unique(y[pos])) > 1:
            assignment[1:, pos] = rng.permuted(assignment[1:, pos], axis=1)
            mutable += len(pos)
    logp = np.zeros(DRAWS + 1)
    for j, size in enumerate(n):
        k = assignment[:, levels == j].sum(axis=1)
        logp += log_probability(size, k, base)
    gains = logp / len(y) + loss(y, base).mean()
    return {
        "n": len(y),
        "mutable": mutable,
        "gain": gains[0],
        "range95": np.quantile(gains[1:], [0.025, 0.975]).tolist(),
        "at_least": int((gains[1:] >= gains[0] - 1e-10).sum()),
        "draws": DRAWS,
    }


def conditional(rows, rate):
    """Check whether the association with grants can vary at both margins."""
    y = np.array([x for _, x in rows])
    names = [p.name for p, _ in rows]
    codes = [p.code for p, _ in rows]
    flags = cycle_support([(p.name, p.code, x) for p, x in rows])
    return {
        "n": len(rows),
        "name_given_code": exchangeable(y, names, codes, rate),
        "code_given_name": exchangeable(y, codes, names, rate),
        "mutable": int(flags.sum()),
        "mutable_grants": sum(
            p.label for (p, _), active in zip(rows, flags, strict=True) if active
        ),
    }


def previous(source, target, *, gap=1, width=0, opened=None):
    """All inputs are postings. Outcomes are the binary statements alone."""
    histories = []
    for p, x in target:
        visible = [
            (q, t)
            for q, t in source
            if (p.day - q.day).days >= gap and (opened is None or q.day < opened)
        ]
        base = (sum(t for _, t in visible) + 1) / (len(visible) + 2)
        own = [
            t
            for q, t in visible
            if p.name == q.name
            and p.code != q.code
            and (not width or p.code[:width] != q.code[:width])
        ]
        other = [t for q, t in visible if p.code == q.code and p.name != q.name]
        histories.append((x, p.name, p.code[:4], base, own, other))
    return histories


def sequential(history):
    base = np.array([v[3] for v in history])
    y = np.array([v[0] for v in history])
    name = np.array([v[1] for v in history])
    hs4 = np.array([v[2] for v in history])
    pred = {"base": base}
    result = {}
    masks = {"all": np.ones(len(history), bool)}
    for i, k in ((4, "own"), (5, "other")):
        pred[k] = np.array([(v[3] + sum(v[i])) / (1 + len(v[i])) for v in history])
        masks[k] = np.array([len(v[i]) > 0 for v in history])
    for key, keep in masks.items():
        if not keep.any():
            result[key] = {"n": 0}
            continue
        item = score(y[keep], {k: p[keep] for k, p in pred.items()})
        model = "other" if key == "other" else "own"
        gains = loss(y[keep], base[keep]) - loss(y[keep], pred[model][keep])
        item["over_base"] = {
            k: cluster(gains, level[keep], resample=False)
            for k, level in (("name", name), ("hs4", hs4))
        }
        result[key] = item
    return result


def analyze(census, remaining, rate):
    return {
        "bounds": pooling_bounds(
            [p.name for p, _ in remaining],
            [p.code for p, _ in remaining],
            [x for _, x in remaining],
            rate,
        ),
        "conditional": {
            k: conditional(rows, rate)
            for k, rows in (
                ("fresh", [(p, x) for p, x in remaining if x >= 0]),
                ("full1", census[1]),
                ("full2", census[2]),
                ("combined", census[1] + census[2]),
            )
        },
        "sequence": {f"same{n}": sequential(previous(rows, rows)) for n, rows in census.items()},
        "across": {
            key: sequential(previous(census[1], census[2], **opt))
            for key, opt in (
                ("all", {}),
                ("earlier_week", {"gap": 8}),
                ("other_chapter", {"width": 2}),
                ("at_open", {"opened": DATES[2][0]}),
            )
        },
    }


def document_inputs(source, sample, opened=None):
    """Report history only, available also for applications without their own PDF."""
    history = previous(source, [(row.post, 0) for row in sample.first], opened=opened)
    entries = []
    for _, _, _, mean, own, others in history:
        row = []
        for prior in (own, others):
            row.extend(
                (
                    bool(prior),
                    np.log1p(len(prior)),
                    (sum(prior) - len(prior) * mean) / (len(prior) + 1),
                )
            )
        entries.append(row)
    return np.asarray(entries)


def forecast_marks(plan, samples, census):
    """After seeing outcomes, ask if earlier public statements help with grants.

    Refit on List 1 only. Compare with visibility and size of the available
    histories alone, and use all first postings for evaluation.
    """
    from filing_game import binary_fit
    from filing_metrics import paired
    from filing_predict import Scale, history_matrix
    from scipy.special import expit

    training = samples[1]
    test = samples[2]
    y = test.y["grant"]
    rows = training.first + test.first
    prior = plan.scalers["both"].apply(history_matrix(rows, "both"))
    design = np.column_stack((plan.features[plan.positions(rows)], prior))
    n = len(training.first)
    mark = training.y["grant"]
    before = document_inputs(census[1], training)
    scores = {}
    for name, source, opened in (
        ("within", census[2], None),
        ("across", census[1] + census[2], None),
        ("at_open", census[1], DATES[2][0]),
    ):
        current = document_inputs(source, test, opened)
        extra = Scale.learn(before).apply(np.vstack((before, current)))
        if extra.shape[1] != 6:
            raise ValueError("No variation in previous statements")
        forecast = {
            "original": test.marks["both"],
            "activity": test.marks["activity"],
            "rate": test.marks["rate"],
        }
        for k, features in (
            ("access", [0, 1, 3, 4]),
            ("own", [0, 1, 3, 4, 2]),
            ("rivals", [0, 1, 3, 4, 5]),
            ("both", range(6)),
        ):
            x = np.column_stack((design, extra[:, features]))
            b, _ = binary_fit(x[:n], mark)
            forecast[k] = expit(x[n:] @ b)
        group = {
            "name": [r.post.name for r in test.first],
            "hs4": [r.post.code[:4] for r in test.first],
        }
        scopes = {
            "known_name": current[:, 0] > 0,
            "other_name": current[:, 3] > 0,
            "by_close": np.asarray([r.lag <= 0 for r in test.first]),
        }
        scores[name] = {
            "all": score(y, forecast),
            "subsets": {
                k: score(y[use], {m: v[use] for m, v in forecast.items()})
                if use.any()
                else {"n": 0}
                for k, use in scopes.items()
            },
            "increment": {
                k: paired(y, forecast, k, "access", group) for k in ("own", "rivals", "both")
            },
        }
    return scores
