"""Run explicitly with the scientific environment. No dependency for regular collection."""

from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pytest
from filing_game import (
    GAIN,
    REGIMES,
    WEIGHT,
    M,
    Rule,
    Z,
    binary_fit,
    build,
    entry,
    objective,
    solve,
)
from filing_inputs import Market
from filing_posts import Post, histories
from filing_predict import Forecast, Scale, conditional, design, history_matrix
from scipy.optimize import brentq
from scipy.special import expit


@pytest.mark.parametrize("rho", [0, 0.25, 1])
def test_independent_scalar_roots_and_capacity(rho):
    rng = np.random.default_rng(141)
    m = np.exp(rng.uniform(-5, 6, 200))
    a = rng.uniform(0.0005, 0.9999, len(m))
    h = rng.choice([0.1, 1], len(m))
    result, dm, _ = solve(m, a, h, rho)
    for i, (mass, approval, gain) in enumerate(zip(m, a, h, strict=True)):

        def difference(t, mass=mass, approval=approval, gain=gain):
            return t - mass * min(1.0, 2 * gain * approval * np.exp(-rho * t * approval))

        assert brentq(difference, 0.0, mass) == pytest.approx(result[i], abs=1e-10)
    assert (dm > 0).all() and (dm <= 1).all()
    assert np.max(abs(result / m - entry(result, a, h, rho))) < 1e-13
    assert np.any(result == m) and np.any(result < m)


@pytest.mark.parametrize("rule", list(REGIMES.values()))
def test_joint_gradient_and_marks(rule):
    rng = np.random.default_rng(17)
    x = np.column_stack([np.ones(13), rng.normal(size=(13, 2))])
    p = rng.uniform(0.1, 0.8, len(x))
    k = rng.poisson(1.8, len(x))
    g = rng.binomial(k, 0.2)
    v = np.array([1.3, 0.4, -0.2, -1.1, 0.2, 0.7, 1.2, -0.4])
    b = v if rule.statistical else v[:3] if rule.early else v[:6]

    def evaluate(z):
        return objective(z, x, p, k, g, rule)

    step = 1e-5 * np.eye(len(b))
    expected = np.array([(evaluate(b + d)[0] - evaluate(b - d)[0]) / 2e-5 for d in step])
    assert np.max(abs(expected - evaluate(b)[1])) < 2e-8
    if rule.early:
        assert objective(b, x, p, k, k, rule)[0] == evaluate(b)[0]
    states, _ = build(x, p, b, rule)
    assert np.max(abs(states.weight.sum(axis=1) - 1)) < 1e-14
    assert np.all(states.opening() >= states.award())
    assert np.all((states.arrival() > 0) & (states.arrival() < 1))


def test_arrival_posterior_uses_distinct_name_and_silence():
    x = np.ones((2, 1))
    p = np.array([0.2, 0.6])
    states, _ = build(x, p, np.array([1.0, -1.0]), Rule())
    assert np.allclose(states.weight @ Z, p)
    assert np.allclose(states.weight @ M, 1)
    for own in (True, False):
        post = states.posterior([0, 1], [0.1, 0.9], [0, 3], arrival=own)
        for i, (tau, n) in enumerate(((0.1, 0), (0.9, 3))):
            r = states.rate[i]
            weights = (p[i] * Z + (1 - p[i]) * (1 - Z)) * WEIGHT
            likelihood = (tau * r) ** n * np.exp(-tau * r)
            if own:
                likelihood *= r
            assert np.allclose(post[i], weights * likelihood / (weights @ likelihood))
    clair = states.posterior([0, 1], [0, 0], [0, 0], arrival=True)
    assert np.allclose((clair * states.success).sum(axis=1), states.arrival())


def test_same_predictions_opposing_overlap_assumptions():
    states, _ = build(np.ones((1, 1)), np.array([0.3]), np.array([1.0, -1.0]), Rule())
    for overlap in (0, 0.6, 1):
        mass = states.rate / entry(states.rate, states.success, GAIN, overlap)
        rate, _, _ = solve(mass, states.success, GAIN, overlap)
        assert np.allclose(rate, states.rate)
        if not overlap:
            assert (mass < states.mass).any()


def test_binary_grouped_matches_repeated_fit():
    x = np.array([[1, -1], [1, 0], [1, 0.7], [1, 2]])
    k = np.array([7, 0, 3, 12])
    g = np.array([1, 0, 1, 11])
    chosen = np.array([j < n for n, den in zip(g, k, strict=True) for j in range(den)])
    grouped, _ = binary_fit(x, g, k)
    each, _ = binary_fit(np.repeat(x, k, axis=0), chosen.astype(int))
    assert np.max(abs(expit(x @ grouped) - expit(x @ each))) < 1e-8
    with pytest.raises(ValueError, match="binary"):
        binary_fit(x, np.zeros(4))


def test_unseen_features_and_no_lookahead():
    menu = [
        Market(f"{i:02d}34567890", 10 * i, 25, i, 3, 0.4, i, 0.3, 2, 0.5, False, False)
        for i in range(11, 16)
    ]
    x = design(menu, 3, "full")
    assert np.array_equal(x[:3], design(menu[:3], 3, "full"))
    assert np.array_equal(x[3:, -6:], np.zeros((2, 6)))
    later = [*menu[:3], replace(menu[3], china=10**20), menu[4]]
    assert np.array_equal(x[:3], design(later, 3, "full")[:3])
    day = date(2018, 7, 14)
    docs = [
        Post(1, "a", menu[0].code, day),
        Post(2, "b", menu[0].code, day + timedelta(days=1)),
        Post(3, "a", menu[0].code, day + timedelta(days=4)),
        Post(4, "c", menu[1].code, day + timedelta(days=4)),
    ]
    arr = histories(docs, menu, 1)
    states, _ = build(np.ones((5, 1)), np.full(5, 0.3), np.array([1.0, -1.0]), Rule())
    scales, params = {}, {}
    for name in ("time", "own", "rivals", "both", "docs"):
        raw = history_matrix(arr, name)
        scales[name] = Scale.learn(raw)
        params["history/" + name] = np.ones(x.shape[1] + scales[name].apply(raw).shape[1])
    plan = Forecast(
        [m.code for m in menu],
        3,
        {"grant": {"game": states.arrival()}},
        {"game": states},
        x,
        scales,
        params,
        {},
        [-100, -90, -86, -80],
    )
    full = conditional(plan, arr)
    prefix = conditional(plan, arr[:2])
    for key, pred in prefix.items():
        assert np.allclose(pred, full[key][:2])
    assert full["game_post"][0] == full["game_post"][2]
    flipped = conditional(plan, [replace(r, post=replace(r.post, status="Granted")) for r in arr])
    assert all(np.array_equal(full[k], flipped[k]) for k in full)


def test_loss_orientation_ties_and_group_deletions():
    from filing_metrics import auc, cluster, loss, score

    y = np.array([1, 1, 0, 0, 0])
    p = np.array([0.9, 0.5, 0.3, 0.5, 0.8])
    assert auc(y, p) == pytest.approx(4.5 / 6)
    assert np.isfinite(loss(y, 1 - y)).all()
    change = loss(y, np.full(5, 0.5)) - loss(y, p)
    labels = np.array([1, 2, 2, 3, 3])
    check = cluster(change, labels)
    direct = [change[labels != k].mean() for k in (1, 2, 3)]
    assert check["delete"] == pytest.approx([min(direct), max(direct)])
    assert check == cluster(change, labels)
    assert check["mean"] == pytest.approx(change.mean())
    with pytest.raises(ValueError):
        score(y, {"bad": p * 1.3})
    with pytest.raises(ValueError):
        score([], {})


def test_zero_repeats_cannot_change_a_first_forecast():
    from filing_metrics import score

    selected = np.array([1, 0, 1])
    for predictions in (np.array([0.5, 0.2, 0.9]), np.array([0.7, 0.3, 0.6])):
        repeated = score(np.repeat(selected, 7), {"p": np.repeat(predictions, 7)})
        identical = score(selected, {"p": predictions})
        assert repeated["values"]["p"] == pytest.approx(identical["values"]["p"])
