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
