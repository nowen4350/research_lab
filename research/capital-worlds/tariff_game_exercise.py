"""Explicit numerical exercise with the offline NumPy and SciPy stack."""

import numpy as np
import pytest
from tariff_game_fit import INDEPENDENT, likelihood, menu, predict_fold, splits
from tariff_game_model import GAMES, PRIORITY, Game, continuation, log_probs, response


def example():
    rows = []
    for i in range(120):
        hs = f"{10 + i // 12:02d}{i // 4:02d}{i % 4:02d}"
        rows.append(
            {
                "hs": hs,
                "industry": str(i // 12),
                "history": [i % 3, i % 2, 0, 0, 0, 0],
                "x": [(i % 13) / 12] + [0] * 13,
                "change": [i % 7],
                "v": (i + 1) / 120,
                "p": 0.1 + (i % 8) / 10,
                "us": [1, i % 2, i % 3 == 0],
                "first": i % 3 > 0,
            }
        )
    return menu(rows), np.array([i // 2 % 3 for i in range(len(rows))])


def test_one_fold():
    data, y = example()
    train, test = next(splits(data, "sector"))
    assert not set(data.family[train]) & set(data.family[test])
    results = {}
    for name, pred, norm in predict_fold(data, train, test, y[train]):
        assert norm < 1e-6
        if name in GAMES or name == "game_schedule":
            game = GAMES.get(name, Game())
            terms = continuation(game, data.vulnerability[test], data.pressure[test])
            prediction = response(pred, terms, data.prior[test], data.first[test])
            assert prediction.cost.shape == (24, 2)
            assert np.all(prediction.cost >= 0)
            assert np.all(prediction.success_high[~data.first[test]] == 0)
            assert np.all(prediction.success_high[data.first[test]] > 0)
            pred = prediction.probabilities.mean(axis=1)
        else:
            shift = 0 if name in INDEPENDENT else PRIORITY[None, :, None]
            pred = np.exp(log_probs(pred[:, None, :] + shift)).mean(axis=1)
        np.testing.assert_allclose(pred.sum(axis=1), 1)
        results[name] = pred
    assert len(results) == 12 and results["family"].shape == (24, 3)


@pytest.mark.parametrize("shared", [False, True])
def test_gradient(shared):
    rng = np.random.default_rng(28)
    x = np.column_stack((np.ones(12), rng.normal(size=(12, 3))))
    offset = rng.normal(size=(12, 2))
    f = likelihood(x, np.arange(12) % 3, np.arange(12) // 3, offset, shared, 0.005)
    b = rng.normal(size=8)
    h = 1e-5
    numeric = [(f(b + h * d)[0] - f(b - h * d)[0]) / (2 * h) for d in np.eye(8)]
    np.testing.assert_allclose(numeric, f(b)[1], atol=1e-9)


def test_joint_is_not_product_of_marginals():
    x = np.ones((6, 1))
    y = np.array([1, 1, 0, 0, 2, 2])
    family = np.array([1, 1, 2, 2, 3, 3])
    intercept = np.array([1.75, -1.1])
    state = np.exp(log_probs(intercept + np.array([[-1.4], [1.4]])))
    objective = likelihood(x, y, family, 0, True, 0.005)
    truth = -np.log((state**2).mean(axis=0)).sum() / 6
    assert objective(intercept)[0] == pytest.approx(truth)
    assert truth != pytest.approx(-np.log(state.mean(axis=0)).mean())


def test_signal_and_backdown_against_integration():
    from tariff_game_model import AVOID, LOAD

    rng = np.random.default_rng(42)
    v = np.array([0.0, 0.1, 0.6, 1.0])
    u = np.array([1.0, 0.0, 0.5, 1.0])
    terms = continuation(Game(ceiling=0.5), v, u)
    d = (v * u)[:, None] * AVOID
    assert terms.concession[-1, 1] == 1
    c = (np.arange(10000) + 0.5) / 20000
    integral = v[:, None] * LOAD - np.maximum(0, d[..., None] - c).mean(axis=-1)
    np.testing.assert_allclose(terms.loss, integral, atol=1e-10)
    index = rng.normal(size=(4, 2))
    prior = np.array([0.4, 0.5, 0.1, 0.8])
    signal = response(index, terms, prior, True)
    gain = 0.7 * (signal.load_silent - signal.load_high)
    fractions = (c < gain[..., None]).mean(axis=-1)
    np.testing.assert_allclose(signal.success_high, 0.7 * fractions, atol=4e-5)
    pt = prior[:, None] * signal.success_high
    np.testing.assert_allclose(
        pt + (1 - pt) * signal.posterior, np.repeat(prior[:, None], 2, axis=1)
    )
    assert np.all(signal.posterior < prior[:, None])
    # Full revelation integrates the two type-specific choices, not the indices.
    base = index[:, None, :] + PRIORITY[None, :, None]
    full = response(index, terms, prior, False, full=True)
    expected = sum(
        w[:, None, None] * np.exp(log_probs(base + terms.offset(np.full(len(v), r))[:, None, :]))
        for w, r in [(prior, 1), (1 - prior, 0)]
    )
    np.testing.assert_allclose(full.probabilities, expected)


def test_holdout_labels_cannot_influence_their_own_predictions():
    from tariff_game_predict import fit_indices, play

    data, labels = example()
    _, test = next(splits(data, "sector"))
    poisoned = labels.copy()
    poisoned[test] = (poisoned[test] + 1) % 3
    original, _ = fit_indices(data, labels, "sector")
    altered, _ = fit_indices(data, poisoned, "sector")
    for name, index in original.items():
        np.testing.assert_array_equal(index[test], altered[name][test])
    assert np.any(original["history"] != altered["history"])
    for case in ("game", "broad", "full", "no_channel"):
        observed = play(data, original, case, test, data.pressure[test])
        altered_prediction = play(data, altered, case, test, data.pressure[test])
        np.testing.assert_array_equal(observed.probabilities, altered_prediction.probabilities)


def test_industry_purge_and_standardization():
    from tariff_game_fit import design

    data, _ = example()
    data.industry[::3] = "A"
    visits = np.zeros(len(data.x))
    for train, test in splits(data, "industry"):
        assert not set(data.industry[train]) & set(data.industry[test])
        visits[test] += 1
    assert np.all(visits == 1)
    raw = np.array([[0, 0], [1, 0], [2, 0], [1000, 1]], float)
    x = design(raw, [0, 1, 2], quadratic=True)
    assert x.shape == (4, 3)
    assert x[-1, 1] == 5 and x[-1, 2] == 5
    np.testing.assert_allclose(x[:3, 1:].mean(axis=0), 0, atol=1e-14)
    np.testing.assert_allclose(x[:3, 1:].std(axis=0), 1)


def test_counterfactual_costs_are_recomputed():
    from tariff_game_predict import forecast

    data, labels = example()
    _, pred, cost, diagnostics = forecast(data, labels, "sector")
    assert diagnostics["observed_equal"] == 240
    assert diagnostics["fits"] == 60
    assert diagnostics["max_residual"] < 1e-12
    assert len(pred) == 15
    assert len(cost) == 7
    for name, c in cost.items():
        assert c.shape == (20, 2, 2, 3)
        np.testing.assert_array_equal(c[:, :, 0, 1], c[:, :, 1, 1])
        if name == "no_reward":
            np.testing.assert_array_equal(c[:, :, 0], c[:, :, 1])
        else:
            assert np.any(c[:, :, 0, 2] != c[:, :, 1, 2])
    np.testing.assert_array_equal(pred["game"][~data.first], pred["no_channel"][~data.first])
    np.testing.assert_array_equal(pred["game"][data.first], pred["broad"][data.first])


def test_losses_against_joint_mixture():
    from tariff_game_score import metrics, mixture

    states = np.array(
        [
            [[0.8, 0.1, 0.1], [0.2, 0.2, 0.6]],
            [[0.1, 0.5, 0.4], [0.1, 0.3, 0.6]],
            [[0.3, 0.5, 0.2], [0.8, 0.1, 0.1]],
        ]
    )
    y = np.arange(3)
    p, joint = mixture(states, np.array(["a", "a", "b"]), y, [0.25, 0.75])
    truth = (0.75 * 0.8 * 0.5 + 0.25 * 0.2 * 0.3) * (0.25 * 0.2 + 0.75 * 0.1)
    assert joint == pytest.approx(-np.log(truth) / 3)
    assert p[0, 0] == pytest.approx(0.65)
    scores = metrics(p, y)
    assert scores["loss"] == pytest.approx(scores["named"] + 2 / 3 * scores["timing"])
    assert scores["loss"] != pytest.approx(joint)
    assert scores["brier"] == pytest.approx(
        sum((p[i, j] - (i == j)) ** 2 for i in y for j in y) / 3
    )


def test_matched_ranking_and_ties():
    from types import SimpleNamespace

    from tariff_game_score import contrast, ranking

    data = SimpleNamespace(
        chapter=np.array([1] * 4 + [2] * 2),
        family=np.array(["a"] * 4 + ["b"] * 2),
        history=np.array([[1] * 6] * 3 + [[0] * 6] * 3),
    )
    labels = np.array([1, 2, 0, 1, 2, 0])
    rows = [{"trade": v} for v in (1, 2, 1, 99, 0, 1)]
    probs = {"same": np.full((6, 3), 1 / 3)}
    t = ranking(data, rows, probs, labels, "detailed")
    assert t["pairs"] == 3 and t["products"] == 5
    assert t["pooled"] == {"same": 0.5, "trade": 0.5}
    assert t["equal"]["trade"] == pytest.approx(0.375)
    check = contrast(np.array([0.1, 0.2, -0.1]), np.array([1, 1, 2]))
    assert check["omit_one"] == pytest.approx([-0.1, 0.15])
    assert not check["passes"]
    with pytest.raises(ValueError):
        contrast(np.array([0.1]), np.array([1]))


def test_linked_priorities_against_enumeration():
    from itertools import product

    from tariff_game_decision import interval, joint
    from tariff_game_policy import linked

    rng = np.random.default_rng(301)
    family = np.array([0, 1, 1, 2, 3, 3, 3])
    for _ in range(10):
        c = rng.random((7, 2, 3))
        result = linked(c, family)
        cases = np.stack(
            [c[np.arange(7), np.array(z)[family]] for z in product(range(2), repeat=4)]
        )
        costs = cases.mean(axis=1)
        assert result["linked_robust"] == pytest.approx(joint(costs))
        assert result["linked_ex_ante"] == pytest.approx(interval(costs.mean(axis=0)))
        slack = costs[:, 0] + costs[:, 2] - 2 * costs[:, 1]
        assert result["linked_state_slack_range"] == pytest.approx([min(slack), max(slack)])
        gains = [
            min(v[i, 1] + v[j, 1] - v[i, 0] - v[j, 2] for v in cases)
            for i in range(7)
            for j in range(7)
            if i != j
        ]
        assert result["best_minimum"] == pytest.approx(max(gains))
        assert result["positive_all_states"] == sum(g > 0 for g in gains)


def test_support_boxes_against_scalar_intervals():
    from tariff_game_decision import ERRORS, classify
    from tariff_game_policy import support

    rng = np.random.default_rng(1234)
    costs = rng.random((500, 2, 3)) * 0.04
    costs[:, 1, 1] = costs[:, 0, 1]
    t = support(costs, detail=True)
    for e in ERRORS:
        counts = np.array([[classify(cost, e) for cost in pair] for pair in costs])
        for key in ("support", "reject"):
            assert t["error"][str(e)][key] == (counts == key).sum(axis=0).tolist()
        assert t["error"][str(e)]["opposite"] == sum(
            set(row) == {"support", "reject"} for row in counts
        )
    with pytest.raises(ValueError):
        support(costs[:0])


@pytest.mark.parametrize("hidden,low_s", [(False, 0.0), (False, 0.35), (True, 0.0)])
def test_alternate_signals_against_two_type_iteration(hidden, low_s):
    from tariff_game_challenge_predict import alternate_signal

    data, _ = example()
    index = np.random.default_rng(87).normal(size=(120, 2))
    terms = continuation(Game(), data.vulnerability, data.pressure)
    p = data.prior[:, None]
    out, cost, error = alternate_signal(index, terms, data.prior, hidden=hidden, low_success=low_s)
    high, low = np.full((120, 2), 0.4), np.full((120, 2), 0.02)
    for _ in range(80):
        message = p * high + (1 - p) * low
        views = []
        for belief in (p * high / message, p * (1 - high) / (1 - message)):
            u = index[:, None, :] + PRIORITY[None, :, None] + terms.offset(belief)
            views.append(np.exp(log_probs(u)))
        gain = ((views[1] - views[0])[:, :, 1:] * terms.load[:, None, :]).sum(axis=-1)
        if hidden:
            gain = gain.mean(axis=1, keepdims=True)
        high = 0.7 * np.clip(0.7 * gain / 0.5, 0, 1)
        low = low_s * np.clip(low_s * 0.1 * gain / 0.5, 0, 1)
    m = message[..., None]
    np.testing.assert_allclose(out, m * views[0] + (1 - m) * views[1], atol=1e-13)
    assert error < 1e-12
    if low_s == 0 and not hidden:
        original = response(index, terms, data.prior, True)
        np.testing.assert_allclose(cost, original.cost, atol=1e-14)


def test_extra_fits_keep_original_holdouts():
    from tariff_game_challenge_predict import twins

    data, labels = example()
    _, test = next(splits(data, "sector"))
    other = labels.copy()
    other[test] = (labels[test] + 1) % 3
    f, g, c, norm, error = twins(data, labels)
    f2, g2, c2, _, _ = twins(data, other)
    for a, b in ((f, f2), (g, g2)):
        np.testing.assert_array_equal(a[test], b[test])
    assert c.shape == c2.shape == (20, 2, 2, 3)
    assert norm < 1e-6 and error < 1e-12


def test_maximin_packages_against_all_actions_and_state_vectors():
    from itertools import product

    from tariff_game_package import package

    rng = np.random.default_rng(1899)
    for n in range(2, 8):
        schedules = np.array([x for x in product(range(3), repeat=n) if sum(x) == n])
        changed = (schedules != 1).sum(axis=1)
        for _ in range(12):
            family = np.arange(n) % rng.integers(1, min(5, n + 1))
            costs = rng.integers(0, 100, (n, 2, 2, 3)) / 8
            costs[:, :, 1, 1] = costs[:, :, 0, 1]
            worst = np.full(len(schedules), np.inf)
            for z in product(range(2), repeat=len(set(family))):
                for rule in range(2):
                    table = costs[np.arange(n), np.array(z)[family], rule]
                    gain = table[:, 1].sum() - table[np.arange(n), schedules].sum(axis=1)
                    worst = np.minimum(worst, gain)
            for within in (False, True):
                valid = np.ones(len(schedules), dtype=bool)
                if within:
                    for h in set(family):
                        valid &= (schedules[:, family == h] - 1).sum(axis=1) == 0
                result = package(costs, family, within=within)
                assert result["maximum"] == max(worst[valid])
                use = valid & (changed > 0)
                bound = max([0.0, *(worst[use] / (2 * changed[use]))])
                assert result["critical_error"] == pytest.approx(bound)


def test_indivisible_package_can_fall_below_any_weighted_relaxation():
    from fractions import Fraction

    from tariff_game_package import maximize

    # The weighted upper envelope reaches five. The best pure move secures four.
    program = [[(0, 0, 0, 0), (0, 10, 0, 1), (0, 0, 10, 2), (0, 4, 4, 4)]]
    assert maximize(program, Fraction(0))[:2] == (4, 4)


def test_revealed_support_against_all_priorities():
    from itertools import product

    from tariff_game_challenge_score import reveal
    from tariff_game_decision import ERRORS

    families = np.array([0, 1, 2, 3, 0, 1])
    rng = np.random.default_rng(55)
    for _ in range(20):
        cost = rng.random((len(families), 2, 3)) * 0.02
        result = reveal(cost, families)
        s = np.stack(
            [cost[np.arange(len(cost)), np.array(z)[families]] for z in product(range(2), repeat=4)]
        )
        lower = 2 * (s[:, :, 1] - s[:, :, 0])
        upper = 2 * (s[:, :, 2] - s[:, :, 1])
        free = max(0, (lower - upper).max(axis=1).min() / 8)
        common = max(0, (lower.max(axis=1) - upper.min(axis=1)).min() / 8)
        assert free == pytest.approx(result["free_b_error"])
        assert common == pytest.approx(result["common_b_error"])
        for e in (0, *ERRORS):
            minimum = (lower > upper + 8 * e).sum(axis=1).min()
            with_common = min(
                ((lower > b) | (upper + 8 * e < b)).sum(axis=1).min() for b in lower.ravel()
            )
            assert result["minimum_exceptions"][str(e)] == [minimum, with_common]


def test_lottery_reduces_to_balance_even_if_one_product_can_be_hedged():
    from tariff_game_lottery import certify

    # Both endpoints save one on the first good and lose two on the second.
    # A relaxation that balances only in expectation would wrongly save one.
    cost = np.ones((2, 2, 2, 3))
    cost[0, ..., ::2] = 0
    cost[1, ..., ::2] = 3
    assert certify(cost, [0, 1], "common") == (0, 0)
    assert certify(cost, [0, 1], "common", single=True) == (-1, -1)

    # Each product can save three at one endpoint and lose one at the other.
    # Randomize over the two balanced assignments when its rule is fixed.
    cost[:] = [0, 3, 4]
    cost[:, :, 1, :] = [4, 3, 0]
    assert certify(cost, [0, 1], "product") == (2, 2)
    assert certify(cost, [0, 1], "after") == (0, 0)
    assert certify(cost, [0, 1], "after", single=True) == (-2, -2)
    cost[1, 0, 1, 1] = 0
    with pytest.raises(ValueError, match="Invalid"):
        certify(cost, [0, 1], "product")


def test_lottery_verifier_rejects_unbalanced_draws():
    from tariff_game_bounds import lower

    # Half mass on removing one good and half mass on adding one is invalid.
    with pytest.raises(ValueError, match="Unbalanced"):
        lower(
            np.zeros((2, 2, 2, 2)),
            np.arange(2),
            "product",
            [(1, np.array([0, 2])), (1, np.array([1, 2]))],
            False,
        )


def test_lottery_bounds_against_full_finite_matrix():
    import warnings
    from itertools import product

    from scipy.optimize import linprog
    from tariff_game_lottery import certify

    rng = np.random.default_rng(301)
    for n in (2, 3, 4, 5):
        family = np.arange(n) % 2
        acts = np.array([u for u in product(range(3), repeat=n) if sum(u) == n])
        for rule in ("common", "family", "product", "after", "worlds"):
            worlds = 6 if rule == "worlds" else 2
            c = rng.integers(0, 60, (n, 2, worlds, 3)) / 8
            c[:, :, 1::2, 1] = c[:, :, ::2, 1]
            rows = []
            # Independent full matrix over pure policies and adverse states.
            for z in product(range(2), repeat=2):
                block = c[np.arange(n), np.array(z)[family]]
                if rule == "family":
                    rules = [np.array(r)[family] for r in product(range(2), repeat=2)]
                elif rule == "product":
                    rules = list(product(range(2), repeat=n))
                else:
                    rules = [(r,) * n for r in range(worlds)]
                for r in rules:
                    table = block.max(axis=1) if rule == "after" else block[np.arange(n), r]
                    rows.append(table[:, 1].sum() - table[np.arange(n), acts].sum(axis=1))
            for single in (True, False):
                keep = ((acts == 0).sum(axis=1) == 1) if single else np.ones(len(acts), dtype=bool)
                pay = np.array(rows)[:, keep]
                size = pay.shape[1]
                with warnings.catch_warnings():
                    warnings.filterwarnings(
                        "ignore", message="Unrecognized options detected: .*threads"
                    )
                    truth = linprog(
                        [0] * size + [-1],
                        np.column_stack((-pay, np.ones(len(pay)))),
                        np.zeros(len(pay)),
                        [[1] * size + [0]],
                        [1],
                        bounds=[(0, None)] * size + [(None, None)],
                        options={"threads": 1},
                    )
                assert truth.success
                low, high = certify(
                    c, family, "common" if rule == "worlds" else rule, single=single
                )
                assert float(low) - 1e-8 <= -truth.fun <= float(high) + 1e-8
                assert low <= high and high - low < 1e-10


def test_allocation_normalizes_after_mixing_and_common_log_odds_cancel():
    from tariff_game_allocation_predict import Choice, conditional

    g = Choice(np.arange(2), np.eye(2, dtype=int))
    # Joint probabilities for either singleton, with crossed state dependence.
    p = np.array([[0.8, 0.6], [0.2, 0.7]])
    s = np.stack((1 - p, p / 2, p / 2), axis=2)
    truth = np.array([p[0] @ (1 - p[1]), p[1] @ (1 - p[0])])
    answer = conditional(s, g)
    np.testing.assert_allclose(answer, truth / truth.sum(), atol=1e-14)
    wrong = (p[0] * (1 - p[1]) / (p[0] * (1 - p[1]) + p[1] * (1 - p[0]))).mean()
    assert abs(answer[0] - wrong) > 0.01
    with pytest.raises(ValueError, match="cancel"):
        conditional(s, g, cancel=True)
    odds = np.array([[2.0, 20.0], [1.0, 10.0]])
    p = odds / (1 + odds)
    s = np.stack((1 - p, p * 0.25, p * 0.75), axis=2)
    np.testing.assert_allclose(conditional(s, g, cancel=True), [2 / 3, 1 / 3], atol=1e-14)


def test_allocation_fit_training_boundary_and_gradient():
    from dataclasses import replace

    from tariff_game_allocation_predict import forecast, likelihood, strata

    data, _ = example()
    data = replace(data, history=np.zeros_like(data.history))
    listed = np.arange(len(data.x)) % 4 < 2
    groups = strata(data, listed)
    assert len(groups) == 30 and all(g.alternatives.shape == (6, 4) for g in groups)
    train, test = next(splits(data, "sector"))
    alternative = listed.copy()
    alternative[test] = ~alternative[test]
    first, diag = forecast(data, listed, groups, "sector")
    other, _ = forecast(data, alternative, strata(data, alternative), "sector")
    assert diag["fits"] == 20 and diag["max_gradient"] < 1e-6
    checked = 0
    for i, g in enumerate(groups):
        if g.rows[0] in test:
            checked += 1
            for name in first:
                np.testing.assert_array_equal(first[name][i], other[name][i])
    assert checked == 6
    x = np.random.default_rng(81).normal(size=(len(listed), 5))
    with pytest.raises(ValueError, match="boundary"):
        likelihood(x, groups, train, listed[train])
    source = [g for g in groups if g.rows[0] in train]
    obj = likelihood(x, source, train, listed[train])
    b = np.array([0.3, -0.6, 0.1, 0.4, 0.2])
    h = 1e-5
    fd = [(obj(b + h * d)[0] - obj(b - h * d)[0]) / (2 * h) for d in np.eye(len(b))]
    np.testing.assert_allclose(fd, obj(b)[1], atol=1e-9)
    assert obj(np.zeros_like(b))[0] == pytest.approx(np.log(6) / 4)


def test_allocation_event_scores_the_entire_set_once():
    from itertools import combinations

    from tariff_game_allocation_predict import Choice
    from tariff_game_allocation_score import event, range_without_chapter

    subsets = list(combinations(range(4), 2))
    opts = np.array([[int(i in s) for i in range(4)] for s in subsets])
    subset = Choice(np.arange(4), opts)
    listed = np.array([True, False, True, False])
    # First and third have inclusion .8 and .61, second .30 and fourth .29.
    costs, points = event(subset, [0.2, 0.5, 0.1, 0.01, 0.09, 0.1], listed)
    assert costs == pytest.approx(np.log(2))
    assert points == 4
    assert event(subset, [1 / 6] * 6, listed)[1] == 2
    assert range_without_chapter(np.array([2, 4, 3]), np.array([2, 1, 1]), np.array([1, 1, 2])) == [
        2,
        3,
    ]
