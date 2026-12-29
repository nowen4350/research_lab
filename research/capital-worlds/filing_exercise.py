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


def test_mutable_edges_equal_exhaustive_joint_margins():
    from collections import defaultdict
    from itertools import product

    from filing_measurement import cycle_support

    # Two overlapping cycles, a parallel pair and a leaf. Keep event IDs distinct.
    graph = [
        ("a", "u"),
        ("a", "v"),
        ("b", "u"),
        ("b", "v"),
        ("b", "w"),
        ("a", "w"),
        ("a", "u"),
        ("c", "w"),
    ]
    tables = defaultdict(list)
    for vector in product((0, 1), repeat=len(graph)):
        margins = tuple(
            sum(bit for edge, bit in zip(graph, vector, strict=True) if level in edge)
            for level in "abcuvw"
        )
        tables[margins].append(vector)
    for choices in tables.values():
        expected = np.ptp(choices, axis=0).astype(bool)
        for vector in choices:
            actual = cycle_support([(a, b, x) for (a, b), x in zip(graph, vector, strict=True)])
            assert np.array_equal(actual, expected)
    with pytest.raises(ValueError):
        cycle_support([])


def test_claim_distributions_have_one_state_per_product():
    from filing_measurement import common_claims, high_envelope

    assert common_claims([2], [0.5], 1) == pytest.approx([0.5, 0, 0.5])
    assert common_claims([2, 1], [0.5, 0.25], 0.5) == pytest.approx(
        np.convolve([0.625, 0.25, 0.125], [0.875, 0.125])
    )
    result = high_envelope(
        np.array([0.2, 0.1, 0.5]), np.array([False, True, True]), expected_active=3
    )
    assert result["mean"] == pytest.approx(0.8)
    assert result["at_least_observed"] == pytest.approx(0.15)
    assert result["markov"] == pytest.approx([0.25, 1, 1])
    with pytest.raises(ValueError):
        common_claims([0], [1], 0.7)


def test_selective_additions_match_all_ternary_completions():
    from itertools import product
    from types import SimpleNamespace

    from filing_repeat_score import adverse_costs, group_gain, stress

    labels = (0, 1, 1, 1, 0, 0, 1, 0, 0)
    known = {0: 0, 1: 1, 5: 1, 6: 1}
    rows = [
        SimpleNamespace(post=SimpleNamespace(doc=i, label=v, name=i)) for i, v in enumerate(labels)
    ]
    blocks = [rows[:5], rows[5:]]
    missing = sorted(set(range(len(rows))) - set(known))
    best = np.full(len(missing) + 1, np.inf)
    local = np.full(4, np.inf)
    for pattern in product((None, 0, 1), repeat=len(missing)):
        used = {**known, **{k: v for k, v in zip(missing, pattern, strict=True) if v is not None}}
        gain = 0
        for i, block in enumerate(blocks):
            values = [(used[r.post.doc], r.post.label) for r in block if r.post.doc in used]
            gain += group_gain(
                len(values),
                sum(y for _, y in values),
                sum(x for x, _ in values),
                sum(x * y for x, y in values),
            )
            if i == 0:
                added = len(values) - 2
                local[added] = min(local[added], gain)
        total = len(used) - len(known)
        best[total] = min(best[total], gain)
    assert adverse_costs(blocks[0], known) == pytest.approx(local)
    check = stress(blocks, known)
    assert check["minimum_extra_to_reverse"] == np.flatnonzero(best <= 0)[0]
    assert check["worst_full_per_row"] == pytest.approx(best[-1] / len(rows))


def test_arrival_windows_do_not_use_decisions_or_future_peers():
    from types import SimpleNamespace

    from filing_landmarks import window

    c, d = "1234567890", "1234567891"
    menu = [SimpleNamespace(code=key) for key in [c, d]]
    when = date(2018, 7, 11)
    posts = [
        Post(i, name, code, when + timedelta(days=age))
        for i, (name, code, age) in enumerate(
            [
                ("a", c, 1),
                ("a", c, 2),
                ("a", d, 2),
                ("a", d, 3),
                ("b", d, 3),
                ("b", d, 4),
                ("c", c, 5),
                ("d", c, 8),
                ("c", d, 9),
            ]
        )
    ]
    rows = histories(posts, menu, 1)
    features, new, repeat = window(menu, rows, 3, 5)
    assert features.tolist() == [[1, 1, 1], [1, 0, 1]]
    assert new.tolist() == [0, 1]
    assert repeat.tolist() == [0, 1]
    small = window(menu, histories(posts[:6], menu, 1), 3, 5)
    assert all(np.array_equal(a, b) for a, b in zip((features, new, repeat), small, strict=True))


def test_poisson_window_matches_joint_likelihood():
    from filing_game import States
    from filing_landmarks import probability

    weight = np.array([[0.1, 0.3, 0.6], [0.5, 0.4, 0.1]])
    rates = np.array([[0.05, 0.4, 2], [0.1, 1, 8]])
    law = States(weight, rates, rates, np.full_like(weight, 0.5))
    k = np.array([0, 2])
    p = probability(law, np.array([0, 1]), 0.4, 0.3, k)
    x = weight * np.exp(-0.4 * rates) * (0.4 * rates) ** k[:, None]
    no_more = (x * np.exp(-0.3 * rates)).sum(axis=1) / x.sum(axis=1)
    assert p["posterior"] == pytest.approx(1 - no_more)
    assert p["posterior"][0] == pytest.approx(p["silence"][0])
    assert p["posterior"][1] > p["silence"][1]
    with pytest.raises(ValueError):
        probability(law, np.array([0, 1]), 0.75, 0.4, k)


def test_independent_applicant_equilibrium_and_limits():
    from filing_private import H, equilibrium

    rng = np.random.default_rng(753)
    potential = np.exp(rng.uniform(-4, 6, size=(60, 2)))
    a = rng.uniform(0.02, 0.99, size=(60, 2))
    for rho in (0, 0.25, 1):
        rate, cutoff = equilibrium(potential, a, rho)
        assert np.all(cutoff[:, 0] < 1) and np.any(cutoff[:, 1] > 1)

        def check_one(s, m, prob, rho=rho):
            return s - np.sum(m * prob * np.minimum(1.0, 2 * H * prob * np.exp(-rho * s)))

        for mass, prob, actual in zip(potential, a, rate, strict=True):
            intensity = brentq(check_one, 0.0, mass.sum(), args=(mass, prob))
            assert intensity == pytest.approx(actual @ prob, abs=1e-9)


def test_independent_applicant_mark_gradient_and_margins():
    from filing_private import build as heterogeneous
    from filing_private import objective as private_loss
    from scipy.stats import poisson

    rng = np.random.default_rng(963)
    x = np.column_stack((np.ones(10), rng.normal(size=(10, 2))))
    param = rng.normal(size=6)
    p = rng.uniform(0.1, 0.8, size=len(x))
    counts = np.arange(10)
    grants = counts // 3

    def f(b):
        return private_loss(b, x, p, counts, grants)

    loss, grad = f(param)
    directions = 1e-5 * np.eye(len(param))
    numeric = np.array([(f(param + d)[0] - f(param - d)[0]) / 2e-5 for d in directions])
    assert np.allclose(grad, numeric, atol=1e-7, rtol=1e-7)
    law, _ = heterogeneous(x, p, param)
    states = law.states
    ordered = states.success ** grants[:, None] * (1 - states.success) ** (counts - grants)[:, None]
    likelihood = states.average(poisson.pmf(counts[:, None], states.rate) * ordered)
    assert 0 < law.high.min() <= law.high.max() < 1
    assert law.error < 1e-12
    assert loss == pytest.approx(
        -np.log(likelihood).mean() + 0.005 / 2 * sum(param[i] ** 2 for i in (1, 2, 4, 5))
    )


def test_joint_pooling_predicts_an_ordered_sequence():
    from itertools import product

    from filing_hurdle import beta_loss
    from filing_pool_score import exact_loss, joint, partitions

    labels = partitions({"name": ["a", "a", "a", "b", "b"], "code": ["x", "y", "z", "x", "w"]})
    pi = 0.615
    for c in (0.25, 1.0, 4.0):
        total = np.zeros(3)
        for vector in product((0, 1), repeat=5):
            y = np.array(vector)
            summary = joint(y, labels, pi, c)
            ll = summary["loss"]
            total += np.exp(-5 * np.array([ll[k] for k in ("independent", "code", "name")]))
            sequential = 0.0
            for i, x in enumerate(vector):
                seen = [
                    v for j, v in enumerate(vector[:i]) if labels["name"][j] == labels["name"][i]
                ]
                prob = (pi * c + sum(seen)) / (c + len(seen))
                sequential -= np.log(prob if x else 1 - prob)
            assert sequential == pytest.approx(ll["name"] * len(y))
            assert exact_loss(len(y), y.sum(), pi, c) == pytest.approx(
                beta_loss(pi, c, len(y), y.sum())
            )
        assert total == pytest.approx([1.0, 1.0, 1.0])


def test_pooled_singletons_and_leave_one_heading():
    from filing_pool_score import joint_stress, partitions

    names = ["a", "a", "b", "b", "c", "c", "d", "d"]
    codes = ["x", "y", "x", "y", "z", "v", "z", "v"]
    y = np.array([0, 0, 1, 1, 1, 1, 0, 0])
    h = np.repeat([1, 2], 4)
    out = joint_stress(y, partitions({"name": names, "code": codes}), h, 0.5)
    assert not out["enough"] and not out["passes"]
    assert out["gain"]["code"] > out["gain"]["independent"] > 0
    assert out["delete"]["hs4"]["code"] == pytest.approx([out["gain"]["code"]] * 2)
    assert out["structure"]["code"]["discordant"] == 4


def test_binomial_mixture_allows_arbitrary_omissions():
    from filing_hurdle import compound, envelope

    counts = np.array([1, 2])
    p = np.array([[0.7, 0.7], [1.0, 0.0]])
    w = np.array([[0.25, 0.75], [0.65, 0.35]])
    known = np.convolve([0.3, 0.7], [0.35, 0, 0.65])
    assert compound(counts, p, w) == pytest.approx(known)
    report = envelope(counts, p, w, 1, 1)
    assert report["probability_compatible"] == pytest.approx(known[1:3].sum())
    with pytest.raises(ValueError):
        envelope(counts, p, w, 2, 2)


def test_no_private_timing_update_if_neither_type_saturates():
    from filing_pool import arrive
    from filing_private import build as private_build

    law, parts = private_build(np.ones((1, 1)), np.array([0.3]), np.array([1.0, -4.0]))
    assert parts[3].max() < 1
    assert np.ptp(law.high) < 1e-12 and np.ptp(law.states.success) < 1e-12
    from types import SimpleNamespace

    rows = [SimpleNamespace(lag=0, rivals=v) for v in range(6)]
    high, granted = arrive(law.states, law.high, np.zeros(6, int), rows, [-1, 0, 1])
    assert np.ptp(high) < 1e-12 and np.ptp(granted) < 1e-12


def test_complete_applicant_bounds_match_exhaustive_joint_labels():
    from itertools import product

    from filing_pool_score import joint, partitions
    from filing_reporting import pooling_bounds

    names = list("aaabbbbccdd")
    codes = list("uvwuvwxvwxv")
    frame = partitions({"name": names, "code": codes})
    for partial in (
        [1, -1, -1, 1, 0, 0, -1, 0, -1, -1, -1],
        [1, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0],
        [1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
    ):
        bounds = pooling_bounds(names, codes, partial, 0.6)
        extremes = []
        for bits in product([0, 1], repeat=partial.count(-1)):
            y = np.array(partial)
            y[y < 0] = bits
            out = joint(y, frame, 0.6, 1.0)["loss"]
            extremes.append(
                [
                    out[b] - out[a]
                    for a, b in (("name", "code"), ("name", "independent"), ("code", "independent"))
                ]
            )
        for j, key in enumerate(("name_over_code", "name_over_base", "code_over_base")):
            assert bounds[key] == pytest.approx(
                [np.min(extremes, axis=0)[j], np.max(extremes, axis=0)[j]]
            )


def test_fixed_margins_and_forward_only_history():
    from filing_reporting import exchangeable, previous

    y = np.array([1, 1, 0, 0])
    names = list("aabb")
    shuffled = exchangeable(y, names, list("xyxy"), 0.5)
    assert shuffled["mutable"] == 4
    assert 0.44 < shuffled["at_least"] / shuffled["draws"] < 0.56
    assert exchangeable(y, names, names, 0.5)["at_least"] == shuffled["draws"]
    d = date(2018, 10, 21)
    target = Post(100, "o", "1234567890", d)
    history = [
        (Post(1, "o", "1111111111", d - timedelta(days=3)), 1),
        (Post(2, "i", target.code, d - timedelta(days=1)), 0),
        (Post(3, "o", "2222222222", d), 0),
        (Post(4, "o", "2222222223", d + timedelta(days=1)), 0),
    ]
    actual = previous(history, [(target, 1)])
    assert actual == [(1, "o", "1234", 0.5, [1], [0])]
    assert previous(history, [(target, 1)], gap=2)[0][3:] == (2 / 3, [1], [])
    assert previous(history, [(target, 1)], opened=d - timedelta(days=3))[0][3:] == (0.5, [], [])


def test_document_input_ignores_outcomes_and_future_reports():
    from types import SimpleNamespace

    from filing_reporting import document_inputs

    d = date(2018, 9, 30)
    p = Post(1, "a", "5555555555", d, "Granted")
    target = SimpleNamespace(first=[SimpleNamespace(post=p)])
    old = Post(2, "a", "1111111111", d - timedelta(days=1), "Denied")
    rival = Post(3, "z", p.code, d - timedelta(days=1), "Granted")
    correct = document_inputs([(old, 1), (rival, 0)], target)
    assert correct[0] == pytest.approx([1, np.log(2), 0.25, 1, np.log(2), -0.25])
    # Numeric IDs and earlier approvals must have no role.
    altered = [
        (replace(old, status=None), 1),
        (replace(rival, status=None), 0),
        (replace(old, day=d, doc=4), 0),
        (replace(rival, doc=5, day=d + timedelta(days=1)), 1),
    ]
    assert np.array_equal(document_inputs(altered, target), correct)


def test_proofless_boundary_constant_and_gradient():
    from filing_vintages import cap_constraint

    row = np.array([1.0, -1.0, 0.3])
    beta = np.array([1.15, 0.2, 0.1, 0.6, -0.4, 0.2])
    rule = REGIMES["no_proof"]
    p = np.array([0.4])
    law, _ = build(row[None, :], p, beta, rule)
    for j in (3, 4, 5):

        def gap(b, level=M[j]):
            return cap_constraint(b, row, level, rule.overlap)

        value, jac = gap(beta)
        a = law.success[0, j]
        expected = np.log(2 * a) - rule.overlap * a * law.mass[0, j]
        assert value == pytest.approx(expected)
        assert (value > 0) == (law.rate[0, j] == law.mass[0, j])
        actual = [(gap(beta + d)[0] - gap(beta - d)[0]) / 2e-6 for d in 1e-6 * np.eye(len(beta))]
        assert max(abs(np.asarray(actual) - jac)) < 1e-8


def test_two_margin_polynomial_and_recovery_match_brute_force():
    from collections import Counter
    from itertools import product

    from filing_support import exact_partition, mobile, recovery

    rng = np.random.default_rng(32041)
    seen = 0
    for _ in range(65):
        n = int(rng.integers(3, 11))
        left = rng.integers(0, 3, n).tolist()
        right = rng.integers(0, 3, n).tolist()
        grants = rng.integers(0, 2, n).tolist()
        answers = rng.integers(0, 2, n).tolist()
        rows = list(zip(left, right, grants, answers, strict=True))
        usable = rng.integers(0, 2, n).tolist()
        subset = [
            (a, b, g, x if keep else -1) for (a, b, g, x), keep in zip(rows, usable, strict=True)
        ]

        def margins(a, b, z):
            return (
                Counter(i for i, v in zip(a, z, strict=True) if v),
                Counter(i for i, v in zip(b, z, strict=True) if v),
            )

        target = margins(left, right, grants)
        alternatives = [z for z in product((0, 1), repeat=n) if margins(left, right, z) == target]
        histogram = Counter(
            sum((h - g) * x for h, g, x in zip(z, grants, answers, strict=True))
            for z in alternatives
        )
        assert exact_partition(rows) == histogram == exact_partition(mobile(rows))
        count, marks = exact_partition(rows, marginals=True)
        assert count == len(alternatives)
        assert marks == list(map(sum, zip(*alternatives, strict=True)))
        distances = []
        for z in alternatives:
            changed = [j for j in range(n) if z[j] != grants[j]]
            if changed:
                distances.append((sum(1 - usable[j] for j in changed), len(changed)))
        shortest = recovery(subset)
        if distances:
            seen += 1
            assert (shortest["unknown"], shortest["length"]) == min(distances)
        else:
            assert shortest is None
    assert seen > 20
    assert exact_partition([]) == {0: 1}
    with pytest.raises(ValueError, match="binary"):
        exact_partition([("n", "c", 1, -1)])


def test_tilt_and_extreme_certificates_allow_zero_cost_arcs():
    from filing_support import envelope, extreme_ties, mobile
    from filing_switch import conditional
    from scipy.sparse.csgraph import NegativeCycleError

    first = [(0, 0, 1, -1), (1, 0, 0, -1), (1, 1, 1, -1), (0, 1, 0, -1)]
    second = [(a + 2, b + 2, g, 0) for a, b, g, _ in first]
    edges = mobile(first + second)
    result = envelope(edges)
    assert result["allocations"] == "4"
    assert result["completions"] == 16 and result["flat_completions"] == 6
    assert result["bounds"]["log_gain"] == pytest.approx([np.log(2 / 10), np.log(2 / (1 + 1 / 9))])
    assert extreme_ties(edges, True) == extreme_ties(edges, False) == 2
    with pytest.raises(NegativeCycleError):
        extreme_ties([(a, b, g, 1 - g) for a, b, g, _ in first], True)
    score = conditional({-1: 7, 0: 12, 1: 2})
    assert score["odds"] == pytest.approx(np.sqrt(7 / 2))
    assert score["uniform_upper_tail"] == pytest.approx(14 / 21)


def test_all_four_answer_switches_preserving_both_sides():
    from collections import Counter
    from itertools import combinations

    from filing_forms import Response
    from filing_switch import rectangles

    hidden = []
    for i, (name, code) in enumerate(
        (
            ("a", "u"),
            ("a", "v"),
            ("b", "u"),
            ("b", "v"),
            ("c", "v"),
            ("c", "u"),
            ("a", "t"),
            ("b", "t"),
            ("c", "t"),
        )
    ):
        p = Post(i, name, code, date(2018, 8, 3), "Granted" if i != 8 else "Denied")
        hidden.append((p, Response(i, "no_fields" if i in (4, 5, 6) else "http_403")))
    terms = [1, 2, 4, 8, 16, 32, 64, 128, 256]

    def margins(indices):
        return [
            Counter((getattr(hidden[i][side], key), hidden[i][0].label) for i in indices)
            for side, key in ((0, "name"), (0, "code"), (1, "status"))
        ]

    expected = []
    for a, b in combinations(combinations(range(len(hidden)), 2), 2):
        if not set(a) & set(b) and margins(a) == margins(b):
            expected.append(abs(sum(terms[i] for i in a) - sum(terms[i] for i in b)))
    actual = [delta for delta, _, _ in rectangles(hidden, terms)]
    assert len(expected) >= 2
    assert sorted(actual) == sorted(expected)


def test_order_swap_is_symmetric_and_ties_average_loss():
    from itertools import permutations

    from filing_metrics import loss
    from filing_order import compare, exchange, ranked_loss

    a = np.array([0.3, 0.2, 0.3, 0.2, 0.1])
    b = np.array([0.1, 0.8, 0.4, 0.2, 0.9])
    y = np.array([0, 1, 1, 1, 0])
    totals = []
    for perm in permutations(range(5)):
        if all(a[i] <= a[j] for i, j in zip(perm[:-1], perm[1:], strict=True)):
            totals.append(loss(y[list(perm)], np.sort(b)).mean())
    assert len(totals) == 4
    assert ranked_loss(y, a, b) == pytest.approx(np.mean(totals))
    ab = exchange(y, a, b)
    ba = exchange(y, b, a)
    for k in ("ordering", "distribution", "gain"):
        assert ab[k] == pytest.approx(-ba[k])
    assert ab["gain"] == pytest.approx(loss(y, b).mean() - loss(y, a).mean())
    assert exchange(y, a, a**2)["ordering"] == pytest.approx(0.0)
    assert exchange(y, b, b[::-1])["distribution"] == pytest.approx(0.0)
    groups = np.array([1, 1, 1, 2, 2])
    result = compare(y, a, b, groups)
    deleted = [exchange(y[m], a[m], b[m]) for m in (groups == 1, groups == 2)]
    assert result["delete"]["ordering"] == pytest.approx(sorted(d["ordering"] for d in deleted))
    with pytest.raises(ValueError, match="ranking"):
        ranked_loss(y, a[:3], b)


def test_calibration_never_sees_omitted_counts_or_economics():
    from filing_order import adjust, inputs, linear

    menu = [
        Market(
            str(1000000000 + 1000000 * (i // 3) + i),
            i + 1,
            5 + i,
            2 * i,
            3,
            0.3,
            2,
            0.25,
            1,
            0.5,
            False,
            False,
        )
        for i in range(15)
    ]
    hold = np.arange(3)
    keep = np.arange(3, 15)
    k = np.array([i % 5 for i in range(15)])
    g = k // 2
    extra = np.array([m.activity() for m in menu])
    before = linear(menu, k, g, "full", extra, keep, hold)
    k[hold] = 1000
    g[hold] = 0
    after = linear(menu, k, g, "full", extra, keep, hold)
    assert np.array_equal(before, after)
    train, _ = inputs(menu, keep, hold, "full", extra)
    extra[hold] *= 10000
    changed = [replace(m, china=999) if j < 3 else m for j, m in enumerate(menu)]
    assert np.array_equal(train, inputs(changed, keep, hold, "full", extra)[0])
    logits = np.array([-1.0, 0.0, 1.0])
    b = adjust(logits, np.array([2, 5, 8]), np.full(3, 10))
    assert b == pytest.approx([0.0, np.log(4)], abs=1e-6)


def test_same_omitted_headings_for_game_and_controls(monkeypatch):
    from types import SimpleNamespace

    import filing_order as order

    menu = [
        Market(
            str(1000000000 + 1000000 * (i // 2) + i),
            50 * i,
            80 + i,
            2 * i,
            3,
            0.4,
            3,
            0.3,
            1,
            0.5,
            False,
            False,
        )
        for i in range(24)
    ]
    labels = order.folds(menu)
    assert np.array_equal(order.folds(menu[::-1])[::-1], labels)
    assert np.array_equal(labels[::2], labels[1::2])
    assert set(labels) == set(range(5))
    with pytest.raises(ValueError, match="five"):
        order.folds(menu[:5])

    def dummy(x, prior, k, g):
        beta = np.zeros(2 * x.shape[1])
        beta[0] = np.mean(k)
        beta[x.shape[1]] = np.mean(g) - 1
        law, _ = build(x, prior, beta, REGIMES["game"])
        return {key: (law, np.broadcast_to(Z, law.rate.shape)) for key in ("game", "private")}, {}

    monkeypatch.setattr(order, "fit_pair", dummy)

    def series(switch):
        records = []
        for j, item in enumerate(menu):
            if j % 2:
                for i in range(2):
                    yes = bool(i) or (switch and labels[j] == 0)
                    records.append(
                        Post(
                            2 * j + i + 1,
                            str(i),
                            item.code,
                            date(2018, 7, 15 + i),
                            "Granted" if yes else "Denied",
                        )
                    )
        first = histories(records, menu, 1)
        index = {m.code: i for i, m in enumerate(menu)}
        pos = np.array([index[r.post.code] for r in first])
        return SimpleNamespace(
            menu=menu,
            first=first,
            initial=np.ones(len(first), dtype=bool),
            position=pos,
            counts=np.bincount(pos),
            grants=np.bincount(pos, weights=[r.post.label for r in first]),
        )

    train = series(False)
    before, splits = order.calibration_inputs(train)
    after, _ = order.calibration_inputs(series(True))
    assert sum(f["first"] for f in splits) == len(train.first)
    for stage, mask in (("file", labels == 0), ("grant", labels[train.position] == 0)):
        for key, p in before[stage].items():
            assert np.array_equal(p[mask], after[stage][key][mask])
    assert np.any(before["grant"]["game"] != after["grant"]["game"])


def test_floating_tie_audit():
    from filing_order import check_pairs

    y = np.array([1, 0, 1, 0])
    raw = np.array([0.9, 0.9, 0.2, 0.1])
    moved = raw.copy()
    moved[0] = np.nextafter(raw[0], 1.0)
    audit = check_pairs(y, raw, moved)
    assert audit["changed"] == 1 and audit["auc_change"] == pytest.approx(1 / 8)
    with pytest.raises(ValueError, match="Material reversal"):
        check_pairs(y, raw, raw[::-1])


def test_second_count_includes_all_forced_decisions():
    from filing_assignment_check import direct, reduce_state

    square = [("a", "x", 1), ("a", "y", 0), ("b", "x", 0), ("b", "y", 1)]
    edges = square + [("b", "other", 1), ("other", "other", 0)]
    assert direct(edges) == (2, {(a, b): 1 for a, b, _ in square})
    assert direct(edges[1:]) == (1, {})
    assert reduce_state(((3, 2), (2, 0)), 0, 0) == (None, 0)
    # A single choice forces successive alternations over four margins.
    assert reduce_state(((3, 1), (6, 1), (12, 1), (24, 1)), 1, 0) == ((), 21)
    with pytest.raises(ValueError, match="first grants"):
        direct(square + square)
