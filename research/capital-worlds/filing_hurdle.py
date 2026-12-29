"""Post-score benchmark for the whole vector of first postings and marks.

A hurdle for any posting, Gamma-Poisson counts for subsequent names and
an independent beta propensity for grants within a code. Disposition
forecasts see no marks. Compare joint scores without treating them as products
of arrival scores.
"""

import numpy as np
from filing_competition import count_objective, gamma_poisson
from filing_game import optimize
from filing_metrics import cluster, loss, paired
from filing_predict import design
from scipy.optimize import minimize_scalar
from scipy.special import betaln, gammaln, logsumexp
from scipy.stats import binom


def joint_loss(law, pos, k, g):
    rates = law.rate[pos]
    prob = law.success[pos]
    counts = k[:, None]
    grants = g[:, None]
    weight = law.weight[pos]
    count_log_prob = np.log(weight) - rates + counts * np.log(rates) - gammaln(counts + 1)
    marked = count_log_prob + grants * np.log(prob) + (counts - grants) * np.log1p(-prob)
    return -logsumexp(marked, axis=1)


def beta_loss(mean, precision, k, g):
    a = mean * precision
    b = (1 - mean) * precision
    return betaln(a, b) - betaln(a + g, b + k - g)


def choose_precision(mean, k, g):
    def criterion(value):
        return beta_loss(mean, np.exp(value), k, g).mean()

    fit = minimize_scalar(criterion, bounds=(-8, 8), method="bounded", options={"xatol": 1e-8})
    if not fit.success or abs(fit.x) > 7.999:
        raise ValueError("Check within-code dispersion")
    return np.exp(fit.x)


def hurdle(plan, train, test, key):
    x = design(train.menu + test.menu, plan.split, key)
    return hurdle_scores(x, train, test, key, plan.static["grant"][key], plan.static["file"][key])


def hurdle_scores(x, train, test, key, mean, occurrence):
    """Reuse the same dispersion and count estimation in the calendar sensitivity."""
    split = len(train.menu)
    positive = train.counts > 0
    active = x[:split][positive]
    k = train.counts[positive] - 1
    b, diag = optimize(lambda b: count_objective(b, active, k), np.zeros(x.shape[1] + 1))
    if abs(b[-1]) >= 8:
        raise ValueError("Check count shape")
    precision = choose_precision(mean[:split], train.counts, train.grants)
    shape = np.exp(b[-1])
    result = {"precision": precision, "shape": shape, "max_gradient": diag["max_gradient"]}
    hold = {}
    for series, name, index in (
        (train, "development", slice(0, split)),
        (test, "held", slice(split, None)),
    ):
        counts = series.counts
        grants = series.grants
        mu = x[index] @ b[:-1]
        file = occurrence[index]
        count_loss = loss(counts > 0, file)
        active = counts > 0
        count_loss[active] -= gamma_poisson(mu[active], shape, counts[active] - 1)
        beta = beta_loss(mean[index], precision, counts, grants)
        plain = grants * loss(1, mean[index]) + (counts - grants) * loss(0, mean[index])
        result[name] = {
            "expected_names": np.sum(file * (1 + np.exp(mu))),
            "count_loss": count_loss.mean(),
            "plain": (count_loss + plain).mean(),
            "beta": (count_loss + beta).mean(),
        }
        if name == "held":
            hold[key + "_plain"] = count_loss + plain
            hold[key + "_beta"] = count_loss + beta
    return result, hold


def diagnostics(plan, train, test, private, arrival):
    states = private.states
    pos = np.arange(plan.split, len(plan.codes))
    scores = {"private": joint_loss(states, pos, test.counts, test.grants)}
    for key, law in plan.states.items():
        if key != "opening":
            scores[key] = joint_loss(law, pos, test.counts, test.grants)
    result = {}
    for name in ("activity", "full"):
        result[name], pred = hurdle(plan, train, test, name)
        scores.update(pred)
    headings = [m.code[:4] for m in test.menu]
    chapters = [v[:2] for v in headings]
    result["loss"] = {k: v.mean() for k, v in scores.items()}
    result["joint_gain"] = {
        k: {
            g: cluster(value - scores["private"], levels)
            for g, levels in (("hs4", headings), ("hs2", chapters))
        }
        for k, value in scores.items()
        if k != "private"
    }
    y = test.y["grant"]
    marks = {
        **test.marks,
        "private": arrival,
        "private_prior": states.arrival()[plan.positions(test.first)],
    }
    names = {
        "hs4": [a.post.code[:4] for a in test.first],
        "name": [a.post.name for a in test.first],
    }
    result["grant_gain"] = {
        k: paired(y, marks, "private", k, names)
        for k in ("activity", "both", "rate", "game_post", "private_prior")
    }
    result["invariant_codes"] = {
        "share": int((np.ptp(private.high[pos], axis=1) < 1e-12).sum()),
        "success": int((np.ptp(states.success[pos], axis=1) < 1e-12).sum()),
    }
    result["subgroups"] = reversals(train, test, arrival)
    return result


def reversals(train, test, private):
    """Do favorable subsets survive excluding the largest tariff chapter?"""
    from collections import Counter

    largest = Counter(m.code[:2] for m in test.menu).most_common(1)[0][0]
    chapter = np.asarray([a.post.code[:2] for a in test.first])
    headings = np.asarray([a.post.code[:4] for a in test.first])
    masks = {"own": np.array([a.own_other > 0 for a in test.first])}
    for width in (2, 4):
        seen = {m.code[:width] for m in train.menu}
        masks["unseen" + str(width)] = np.array([h[:width] not in seen for h in headings])
    base = loss(test.y["grant"], test.marks["both"])
    game = base - loss(test.y["grant"], test.marks["game_post"])
    applicant = base - loss(test.y["grant"], private)
    out = {"largest": largest}
    for key, selected in masks.items():
        for label, mask in ((key, selected), (key + "_outside", selected & (chapter != largest))):
            out[label] = {
                "n": int(mask.sum()),
                **{
                    name: cluster(v[mask], headings[mask], resample=False)
                    for name, v in (("game", game), ("private", applicant))
                },
            }
    return out


def compound(counts, probabilities, weights):
    """Sum of binomial mixtures, with the mixture redrawn once per code."""
    total = np.ones(1)
    for n, p, w in zip(counts, probabilities, weights, strict=True):
        if n <= 0 or np.any(p < 0) or np.any(p > 1) or np.any(w < 0):
            raise ValueError("Invalid component")
        local = binom.pmf(np.arange(n + 1)[:, None], n, p) @ w
        total = np.convolve(total, local)
    if abs(total.sum() - 1.0) > 1e-10:
        raise ValueError("Lost count mass")
    return total


def envelope(counts, probabilities, weights, yes, no):
    """Known yes and no bound the total without assumptions on nonresponse."""
    n = int(np.sum(counts))
    upper = n - no
    if not 0 <= yes <= upper <= n:
        raise ValueError("Incompatible known responses")
    pmf = compound(counts, probabilities, weights)
    return {
        "lower": yes,
        "upper": upper,
        "expected": np.arange(n + 1) @ pmf,
        "range95": np.searchsorted(np.cumsum(pmf), [0.025, 0.975]).tolist(),
        "probability_compatible": min(1.0, pmf[yes : upper + 1].sum()),
    }
