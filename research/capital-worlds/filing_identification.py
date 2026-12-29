"""Observational equivalence, value of public coverage and the inference from silence.

The alternative schedules relax the independence restriction on the pool of
potential applicants. We hold the entire marked Poisson process fixed, not
just the probability of observing at least one filing.
"""

import numpy as np
from filing_game import GAIN, States, Z, entry, solve
from filing_posts import earlier


def equivalent_mass(rate, success, gain, overlap):
    participation = entry(rate, success, gain, overlap)
    if np.min(participation) <= 0:
        raise ValueError("Degenerate counterfactual")
    return rate / participation


def implied(rate, success, gain, overlap):
    mass = equivalent_mass(rate, success, gain, overlap)
    rate_back = solve(mass, success, gain, overlap)[0]
    residual = np.max(abs(rate_back - rate))
    if not np.isfinite(mass).all() or not residual < 1e-10:
        raise ValueError("Counterfactual failed to reproduce observed intensity")
    return mass, residual


def overlap_table(law):
    """Counterfactual eligibility limited to the successful organization."""
    out = {}
    for overlap in (0.0, 0.125, 0.25, 0.5, 1.0):
        mass, residual = implied(law.rate, law.success, GAIN, overlap)
        own_only = solve(mass, law.success, GAIN, 0)[0]
        if overlap == 0.25 and np.max(abs(mass / law.mass - 1)) > 1e-12:
            raise ValueError("Failure to recover the fitted mass")
        counter = States(law.weight, mass, own_only, law.success)
        if np.min(own_only - law.rate) < -1e-10:
            raise ValueError("Removing pure free riding reduced participation")
        out[str(overlap)] = {
            "mass": law.average(mass).sum(),
            "max_relative_mass": np.max(mass / law.mass),
            "mean_no_file_relief": law.average(-np.expm1(-overlap * law.success * law.rate)).mean(),
            "own_only_expected_names": counter.average(own_only).sum(),
            "own_only_posted": counter.opening().sum(),
            "own_only_awarded": counter.award().sum(),
            "residual": residual,
        }
    return out


def silence(law, empty):
    """Same marginal prior on hardship, different assignment to hidden states."""
    p = law.weight @ Z
    post = law.posterior(np.arange(len(p)), np.ones(len(p)), np.zeros(len(p)), arrival=False)
    # Frechet endpoints, and independent coupling. A hidden administrative
    # state can be associated with true difficulty in either direction.
    worlds = {
        "aligned": p,
        "independent": p * p,
        "opposed": np.maximum(0.0, 2 * p - 1),
    }
    results = {}
    for name, joint in worlds.items():
        high = np.where(Z == 1, (joint / p)[:, None], ((p - joint) / (1 - p))[:, None])
        if np.max(abs(law.average(high) - p)) > 1e-12:
            raise ValueError("Different ex ante hardship probability")
        posterior = np.sum(post * high, axis=1)
        delta = posterior - p
        mass = np.zeros_like(law.mass)
        residual = 0.0
        for share, h in ((high, 1.0), (1 - high, 0.1)):
            potential, err = implied(law.rate, law.success, h, 0.25)
            mass += share * potential
            residual = max(residual, err)
        results[name] = {
            "after": posterior.mean(),
            "observed_empty_after": posterior[empty].mean(),
            "rises": int((delta > 1e-10).sum()),
            "falls": int((delta < -1e-10).sum()),
            "mass": law.average(mass).sum(),
            "residual": residual,
        }
    return {"prior": p.mean(), "observed_empty_prior": p[empty].mean(), "worlds": results}


def visible(plan, test):
    """Hypothetical additional visible name by the filing deadline.

    No response refit. A focal opportunity is sampled as a posting under the
    original simultaneous game. This is conditional accounting under that
    selection, not a sequential entry equilibrium.
    """
    law = plan.states["game"]
    rows = [r for r in test.first if r.lag <= 0]
    index = plan.positions(rows)
    elapsed = np.array([earlier(plan.lags, r.lag) for r in rows])
    success = law.success[index]
    rate = law.rate[index]
    previous = np.array([r.rivals for r in rows])
    old = law.posterior(index, elapsed, previous, arrival=True)
    results = {"n": len(rows), "rivals": int((previous > 0).sum())}
    cases = {
        "zero": np.zeros(len(rows)),
        "observed": previous,
        "extra_fixed": previous + 1,
        "extra_updated": previous + 1,
    }
    for name, rivals in cases.items():
        weight = (
            old if name == "extra_fixed" else law.posterior(index, elapsed, rivals, arrival=True)
        )
        fail = (1 - 0.25 * success) ** rivals[:, None] * np.exp(
            -0.25 * success * rate * (1 - elapsed[:, None])
        )
        gross = GAIN * success * fail
        results[name] = {
            "high": (weight @ Z).mean(),
            "agency": np.sum(weight * success, axis=1).mean(),
            "silent_relief": np.sum(weight * (1 - fail), axis=1).mean(),
            "silent_value": np.sum(weight * GAIN * (1 - fail), axis=1).mean(),
            "increment": np.sum(weight * gross, axis=1).mean(),
        }
    return results


def analyze(plan, test):
    original = plan.states["game"]
    law = States(
        *(
            v[plan.split :]
            for v in (
                original.weight,
                original.mass,
                original.rate,
                original.success,
            )
        )
    )
    return {
        "observed_rule": {
            "expected_names": law.average(law.rate).sum(),
            "posted": law.opening().sum(),
            "awarded": law.award().sum(),
        },
        "equivalence": overlap_table(law),
        "silence": silence(law, test.counts == 0),
        "visible": visible(plan, test),
    }
