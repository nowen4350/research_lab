"""Generate the menu forecasts and the separate conditional document predictions."""

from dataclasses import dataclass

import numpy as np
from filing_game import GAIN, REGIMES, Z, binary_fit, build, entry, estimate
from filing_posts import calendar, earlier, training_counts
from scipy.special import expit


@dataclass
class Scale:
    mean: np.ndarray
    sd: np.ndarray

    @classmethod
    def learn(cls, raw):
        return cls(raw.mean(axis=0), raw.std(axis=0))

    def apply(self, raw):
        use = self.sd > 1e-9
        return np.clip((raw[:, use] - self.mean[use]) / self.sd[use], -5, 5)


def raw_features(menu, name):
    if name == "prior":
        return np.array([[m.prior] for m in menu])
    if name == "scale":
        return np.array([[m.activity()[0]] for m in menu])
    if name == "activity":
        return np.array([m.activity() for m in menu])
    if name == "rate":
        return np.zeros((len(menu), 0))
    return np.array([m.full() for m in menu])


def design(menu, split, name):
    """Training menu alone determines scaling and the HS2 and HS4 vocabulary."""
    raw = raw_features(menu, name)
    main = Scale.learn(raw[:split]).apply(raw)
    features = [np.ones((len(menu), 1)), main]
    if name == "quadratic":
        a, b = np.triu_indices(main.shape[1])
        extra = main[:, a] * main[:, b]
        features.append(Scale.learn(extra[:split]).apply(extra))
    if name in ("activity", "full", "quadratic"):
        for width in (2, 4):
            keys = sorted({m.code[:width] for m in menu[:split]})
            columns = np.array([m.code[:width] for m in menu])
            features.append((columns[:, None] == np.array(keys)[None, :]).astype(float))
    return np.column_stack(features)


def history_matrix(arrivals, name):
    lag = np.array([row.lag for row in arrivals])
    cols = [lag, np.sign(lag) * np.log1p(abs(lag)), lag > 0, lag**2]
    if name in {"own", "both", "docs"}:
        cols.append(np.log1p([row.own_other for row in arrivals]))
        if name == "docs":
            cols.append(np.log1p([row.repeats for row in arrivals]))
    if name in {"rivals", "both", "docs"}:
        cols.append(np.log1p([row.rivals for row in arrivals]))
    return np.column_stack(cols)


@dataclass
class Forecast:
    codes: list
    split: int
    static: dict
    states: dict
    features: np.ndarray
    scalers: dict
    params: dict
    diagnostics: dict
    lags: list

    def positions(self, arrivals):
        lookup = {c: i for i, c in enumerate(self.codes)}
        return np.array([lookup[a.post.code] for a in arrivals])


def fit(menus, training):
    """No List 2 request argument. All training, transformations and policies live here."""
    menu = menus[1] + menus[2]
    split = len(menus[1])
    k, g = [np.array(a) for a in training_counts(menus[1], training)]
    k0, g0 = [np.array(a) for a in training_counts(menus[1], training, early=True)]
    prior = np.array([m.prior for m in menu])
    stages = ("file", "grant", "any", "early")
    static = {stage: {} for stage in stages}
    params, diagnostics = {}, {}
    full = design(menu, split, "full")
    for name in ("rate", "prior", "scale", "activity", "full", "quadratic"):
        design_all = full if name == "full" else design(menu, split, name)
        tasks = [
            ("file", (k > 0).astype(float), None),
            ("grant", g, k),
            ("any", (g > 0).astype(float), None),
            ("early", (k0 > 0).astype(float), None),
        ]
        for stage, chosen, weights in tasks:
            token = stage + "/" + name
            beta, diagnostics[token] = binary_fit(design_all[:split], chosen, weights)
            params[token] = beta
            static[stage][name] = expit(design_all @ beta)
    states = {}
    for name, rule in REGIMES.items():
        token = "state/" + name
        theta, diagnostics[token] = estimate(
            full[:split],
            prior[:split],
            k0 if rule.early else k,
            g0 if rule.early else g,
            rule,
        )
        params[token] = theta
        law, (dm, _, ds) = build(full, prior, theta, rule)
        if np.min(dm) <= 0 or np.min(ds) <= 0:
            raise ValueError("Numerical clipping in a fitted state")
        if not rule.statistical:
            gain = 0.5 if rule.pooled else GAIN
            implied = entry(law.rate, law.success, gain, rule.overlap)
            gap = float(np.max(np.abs(implied - law.rate / law.mass)))
            if not gap < 1e-12:
                raise ValueError("Unsolved entry response")
            diagnostics["residual/" + name] = gap
        states[name] = law
        if rule.early:
            static["early"]["game"] = law.opening()
        else:
            static["file"][name] = law.opening()
            static["grant"][name] = law.arrival()
            static["any"][name] = law.award()
    forecasts = Forecast(
        [m.code for m in menu],
        split,
        static,
        states,
        full,
        {},
        params,
        diagnostics,
        calendar(training),
    )
    for name in ("time", "own", "rivals", "both", "docs"):
        subset = [row for row in training if name == "docs" or row.initial]
        raw = history_matrix(subset, name)
        scaler = Scale.learn(raw)
        forecasts.scalers[name] = scaler
        features = np.column_stack((full[forecasts.positions(subset)], scaler.apply(raw)))
        marks = np.array([row.post.label for row in subset])
        token = "history/" + name
        params[token], diagnostics[token] = binary_fit(features, marks)
    return forecasts


def conditional(forecasts, arrivals):
    """Apply policies without inspecting a single disposition."""
    indices = forecasts.positions(arrivals)
    predictions = {k: v[indices] for k, v in forecasts.static["grant"].items()}
    for name, scaler in forecasts.scalers.items():
        raw = history_matrix(arrivals, name)
        x = np.column_stack((forecasts.features[indices], scaler.apply(raw)))
        predictions[name] = expit(x @ forecasts.params["history/" + name])
    # A repeat carries its organization's first game forecast. Other controls
    # can also use the current posting date and previous appearances.
    index = {a.post.doc: j for j, a in enumerate(arrivals)}
    first = np.array([index[a.first] for a in arrivals])
    elapsed = np.array([earlier(forecasts.lags, a.lag) for a in arrivals])[first]
    previous = np.array([a.rivals for a in arrivals])[first]
    for name, law in forecasts.states.items():
        if name == "opening":
            continue
        post = law.posterior(indices, elapsed, previous, arrival=True)
        predictions[name + "_post"] = np.sum(post * law.success[indices], axis=1)
        if name == "game":
            silent = law.posterior(indices, elapsed, np.zeros_like(previous), arrival=True)
            predictions["game_silent"] = np.sum(silent * law.success[indices], axis=1)
            predictions["high_post"] = post @ Z
            predictions["high_silent"] = silent @ Z
    return predictions
