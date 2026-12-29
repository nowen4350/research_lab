"""Local game, conditional on the public covariates and the chosen US pressure.

Indices end in (September, December). Probabilities prepend omission. With
family priority known to the governments, solve separately in both states.
"""

from dataclasses import dataclass

import numpy as np

LOAD = np.array([1.0, 0.7])
AVOID = np.array([0.4, 0.7])
PRIORITY = np.array([-1.4, 1.4])
SUCCESS = 0.7
ATTEMPT = 0.5


@dataclass(frozen=True)
class Game:
    ceiling: float = 1.0
    reward: float = 2.5


GAMES = {
    "game": Game(),
    "low_ceiling": Game(ceiling=0.5),
    "high_ceiling": Game(ceiling=2.0),
    "no_reward": Game(reward=0.0),
}


@dataclass(frozen=True)
class Terms:
    load: np.ndarray
    loss: np.ndarray
    reward: np.ndarray
    concession: np.ndarray
    vulnerability: np.ndarray

    def offset(self, belief):
        """Vector of priors or a matrix of state-specific posteriors."""
        state = (slice(None), None) if belief.ndim == 2 else slice(None)
        net = self.vulnerability[state] - 2.5 * (0.1 + 0.9 * belief[..., None])
        return net * self.load[state] + self.reward[state]


def continuation(game, vulnerability, pressure, *, frozen=None):
    """One row per product. Optionally freeze only Beijing's reward at another move."""
    v = np.asarray(vulnerability)[:, None]
    u = np.broadcast_to(pressure, len(v))[:, None]
    if game.ceiling <= 0 or not (np.all((v >= 0) & (v <= 1)) and np.all((u >= 0) & (u <= 1))):
        raise ValueError("Invalid continuation")
    d = u * AVOID * v
    q = np.minimum(1.0, d / game.ceiling)
    load = LOAD - u * AVOID * q
    loss = v * LOAD - d * q + game.ceiling * q**2 / 2
    r = u if frozen is None else np.broadcast_to(frozen, len(v))[:, None]
    reward = game.reward * r * np.minimum(1.0, r * AVOID * v / game.ceiling)
    return Terms(load, loss, reward, q, v)


def log_probs(index):
    """Stable three-way log softmax with omission normalized to zero."""
    z = np.concatenate([np.zeros_like(index[..., :1]), index], axis=-1)
    z -= z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))


@dataclass(frozen=True)
class Response:
    probabilities: np.ndarray
    cost: np.ndarray
    success_high: np.ndarray
    posterior: np.ndarray
    residual: np.ndarray
    load_silent: np.ndarray
    load_high: np.ndarray


def response(index, terms, prior, access, *, full=False):
    """Return product × state responses, integrating reports *after* Beijing acts.

    'access' enables attempts, on its own not disclosure. Under full information
    a high type is identified for free and silence identifies a low type.
    """
    p = np.asarray(prior)[:, None]
    if not np.all((p >= 0) & (p < 1)):
        raise ValueError("Invalid prior")
    base = index[:, None, :] + PRIORITY[None, :, None]
    load = terms.load[:, None, :]
    enabled = np.broadcast_to(access, len(p))[:, None]

    def choose(belief):
        probs = np.exp(log_probs(base + terms.offset(belief)))
        return probs, (probs[..., 1:] * load).sum(axis=-1)

    high, load_high = choose(np.ones_like(p))

    def silence(t):
        belief = p * (1 - t) / (1 - p * t)
        silent, load_silent = choose(belief)
        attempt = np.clip(SUCCESS * (load_silent - load_high) / ATTEMPT, 0, 1)
        return belief, silent, load_silent, t - enabled * SUCCESS * attempt

    lo = np.zeros_like(load_high)
    if full:
        t = np.ones_like(lo)
    elif not enabled.any():
        t = lo
    else:
        hi = np.where(enabled, SUCCESS, lo)
        for _ in range(44):
            mid = (lo + hi) / 2
            above = silence(mid)[-1] >= 0
            lo, hi = np.where(above, lo, mid), np.where(above, mid, hi)
        t = (lo + hi) / 2
    belief, silent, load_silent, residual = silence(t)
    if full:
        residual = np.zeros_like(t)
    pt = p * t
    probs = (1 - pt[..., None]) * silent + pt[..., None] * high
    cost = (probs[..., 1:] * terms.loss[:, None, :]).sum(axis=-1)
    if (
        not np.all(np.abs(residual) < 1e-12)
        or not np.all(np.abs(pt + (1 - pt) * belief - p) < 1e-14)
        or not np.all(np.abs(probs.sum(axis=-1) - 1) < 1e-14)
    ):
        raise ValueError("Invalid reporting equilibrium")
    return Response(probs, cost, t, belief, residual, load_silent, load_high)
