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


def test_missing_answer_bounds_are_sharp():
    from itertools import product

    from filing_claim_score import auc_bounds, difference_bounds
    from filing_metrics import auc, loss

    known = np.array([True, False, True, False, False, True, False])
    y = np.array([1, 0, 0])
    a = np.array([0.8, 0.65, 0.2, 0.1, 0.2, 0.3, 0.3])
    b = np.array([0.5, 0.6, 0.15, 0.5, 0.1, 0.5, 0.2])
    ranks = []
    deltas = []
    for choices in product([0, 1], repeat=int((~known).sum())):
        complete = np.empty(len(a), dtype=int)
        complete[known] = y
        complete[~known] = choices
        ranks.append(auc(complete, a))
        deltas.append((loss(complete, b) - loss(complete, a)).mean())
    assert auc_bounds(y, a, known) == pytest.approx([min(ranks), max(ranks)])
    assert difference_bounds(y, a, b, known) == pytest.approx([min(deltas), max(deltas)])
    assert auc_bounds(y, a[known], np.ones(len(y), dtype=bool)) == pytest.approx(
        [auc(y, a[known])] * 2
    )


def test_constrained_fit_and_rank_strata():
    from filing_claim_score import grouped_rank
    from filing_claims import logistic

    signal = np.arange(6)
    design = np.column_stack((np.ones(len(signal)), signal))
    y = np.array([1, 1, 0, 1, 0, 0])
    train = np.arange(6)
    constrained, info = logistic(design, train, y, positive=True)
    assert info["beta"][-1] == 0
    assert np.allclose(constrained, 0.5)
    free, info = logistic(design, train, y)
    assert info["beta"][-1] < 0 and free[0] > free[-1]
    assert grouped_rank(y, signal, signal // 2) == {"groups": 1, "pairs": 1, "auc": 1.0}


def test_count_and_occupancy_likelihoods():
    from filing_competition import cloglog, count_objective, gamma_poisson
    from scipy.stats import nbinom

    x = np.column_stack([np.ones(5), np.linspace(-2.0, 2.0, 5)])
    counts = np.array([0, 1, 0, 3, 14])
    beta = np.array([0.4, 0.8])
    shape = 0.7
    assert np.allclose(
        gamma_poisson(x @ beta, shape, counts),
        nbinom.logpmf(counts, shape, shape / (shape + np.exp(x @ beta))),
    )
    values = [
        (lambda b: cloglog(b, x, counts > 0, frailty=False), beta),
        (lambda b: cloglog(b, x, counts > 0, frailty=True), beta),
        (lambda b: count_objective(b, x, counts), np.r_[beta, np.log(shape)]),
    ]
    for fun, b in values:
        approx = np.array([(fun(b + d)[0] - fun(b - d)[0]) / 2e-5 for d in np.eye(len(b)) * 1e-5])
        assert np.max(abs(approx - fun(b)[1])) < 1e-8


def test_hypergeometric_margins_match_enumeration():
    from itertools import combinations

    from filing_diagnostics import hypergeom

    for n in range(1, 10):
        for k in range(n + 1):
            for g in range(n + 1):
                successes = [sum(j < k for j in draw) for draw in combinations(range(n), g)]
                truth = np.bincount(successes, minlength=min(k, g) + 1) / len(successes)
                assert np.allclose(hypergeom(n, k, g), truth, rtol=0, atol=1e-13)


def test_profit_inference_can_flip_under_the_same_arrivals():
    from filing_identification import implied, silence

    states, _ = build(np.ones((3, 1)), np.array([0.2, 0.51, 0.8]), np.array([1.0, -1.0]), Rule())
    masses, error = implied(states.rate, states.success, GAIN, 0.25)
    assert np.max(abs(masses - states.mass)) < 1e-12 and error < 1e-12
    world = silence(states, np.array([True, False, True]))["worlds"]
    assert world["aligned"]["falls"] == 3 and world["opposed"]["rises"] == 3
    assert world["independent"]["falls"] == world["independent"]["rises"] == 0


def test_adversarial_additions_have_the_claimed_extrema():
    from itertools import combinations

    from filing_diagnostics import additions

    changes = np.array([-0.4, -0.9, 0.3, 0.1, 0.8, 0.25])
    for k in range(len(changes) + 1):
        values = [sum(g) for i in range(k + 1) for g in combinations(changes, i)]
        assert additions(changes, k) == pytest.approx([min(values), max(values)])


def test_exact_conditional_odds_agree_with_single_table_library():
    from filing_selection import exact_odds
    from scipy.stats.contingency import odds_ratio

    table = np.array([[6, 1], [2, 7]])
    pairs = [(i, j) for i in range(2) for j in range(2) for _ in range(table[i, j])]
    found = exact_odds([pairs])
    ref = odds_ratio(table, kind="conditional")
    assert found["odds"] == pytest.approx(ref.statistic)
    assert found["exact95"] == pytest.approx(tuple(ref.confidence_interval()))
    assert exact_odds([[(1, 1), (1, 0)]]) == {"groups": 0, "n": 0}
    assert exact_odds([[(0, 0), (1, 1)]])["odds"] is None
    assert exact_odds([[(0, 1), (1, 0)]])["odds"] == 0.0


def test_nonrandom_linkage_sensitivity_matches_enumerated_records():
    from itertools import product

    from filing_selection import selection_bounds

    recorded = np.array([[2, 1], [2, 4]])
    missing = [0, 0, 0, 1, 1]
    result = selection_bounds(recorded, [7, 7])
    assert result["assignments"] == 12
    choices = []
    for answers in product([0, 1], repeat=len(missing)):
        table = recorded.copy()
        for x, y in zip(answers, missing, strict=True):
            table[x, y] += 1
        rates = recorded / table
        delta = table[1, 1] / table[1].sum() - table[0, 1] / table[0].sum()
        choices.append((delta, rates.max() / rates.min()))
    assert result["arbitrary"] == pytest.approx(
        [min(d for d, _ in choices), max(d for d, _ in choices)]
    )
    assert result["minimum_to_reverse"] == pytest.approx(min(g for d, g in choices if d <= 0))


def test_repeat_allocation_bounds_with_informative_and_flat_cases():
    from itertools import product
    from types import SimpleNamespace

    from filing_repeat_score import completion_bounds, evaluate_groups

    marks = [0, 1, 1, 0, 1, 0]
    known = {0: 0, 1: 1}
    group = [SimpleNamespace(post=SimpleNamespace(doc=i, label=y)) for i, y in enumerate(marks)]
    bounds = completion_bounds(group, known)
    values = []
    for assignments in product([0, 1], repeat=4):
        pairs = list(zip([0, 1, *assignments], marks, strict=True))
        row = evaluate_groups([("1234", pairs)])
        values.append(row["n"] * row["gain"])
    assert bounds == pytest.approx([min(values), max(values)])
    assert not evaluate_groups([("1234", [(1, 1), (1, 0)])])["passes"]
    assert not evaluate_groups([("1234", [(0, 0), (1, 1)])])["passes"]
