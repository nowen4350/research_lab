"""Compose a dated outside option and public information with the authority game."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction as F

from research.leverage.collective import outcome


def _counts(*xs):
    if any(type(x) is not int or x < 0 for x in xs):
        raise ValueError("Counts must be nonnegative integers")


def _amounts(*xs):
    if any(type(x) not in (int, F) or x < 0 for x in xs):
        raise ValueError("Use nonnegative integers or exact fractions")


def _probabilities(*xs):
    _amounts(*xs)
    if any(x > 1 for x in xs):
        raise ValueError("Probability outside [0, 1]")


@dataclass(frozen=True)
class Basis:
    """Interchangeable output at the same deadline, from a common start."""

    unit: str
    days: int

    def __post_init__(self):
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("A physical unit is required")
        if type(self.days) is not int or self.days <= 0:
            raise ValueError("A positive horizon in days is required")


@dataclass(frozen=True)
class Option:
    """Exercise only when the incremental payoff is strictly positive."""

    basis: Basis
    units: int
    value: F

    def __post_init__(self):
        if not isinstance(self.basis, Basis):
            raise TypeError("An option needs a unit and deadline")
        _counts(self.units)
        _amounts(self.value)
        if self.value and not self.units:
            raise ValueError("No valuable replacement without qualified units")


@dataclass(frozen=True)
class Capacity:
    """Installed units at the deadline, before deciding how to use the surplus."""

    basis: Basis
    installed: int
    prior: int
    eligible: int

    def __post_init__(self):
        if not isinstance(self.basis, Basis):
            raise TypeError("Capacity needs a unit and deadline")
        _counts(self.installed, self.prior, self.eligible)

    @property
    def available(self):
        return min(self.eligible, max(0, self.installed - self.prior))

    def price(self, margin, fee):
        """Margin is net of other uses. Activation costs accrue only on exercise."""
        _amounts(margin, fee)
        return Option(self.basis, self.available, max(F(0), self.available * margin - fee))


@dataclass(frozen=True)
class Authority:
    """Conditional on resistance, then conditional on authorization."""

    approve: F
    execute_if_approved: F

    def __post_init__(self):
        _probabilities(self.approve, self.execute_if_approved)

    @property
    def force(self):
        return self.approve * self.execute_if_approved


@dataclass(frozen=True)
class Case:
    """Both parties see the same signal before committing. Weights sum to one."""

    signal: str
    weight: F
    option: Option
    authority: Authority
    retry: F = F(0)  # Availability conditional on resistance and no force.

    def __post_init__(self):
        _probabilities(self.weight, self.retry)
        if not self.weight or not isinstance(self.signal, str) or not self.signal.strip():
            raise ValueError("Each state needs a public signal and positive probability")
        if not isinstance(self.option, Option) or not isinstance(self.authority, Authority):
            raise TypeError("Expected an option and an authority")


@dataclass(frozen=True)
class Terms:
    """All payoffs are changes relative to the same settlement, in utility units."""

    stake: F
    harm: F
    sanction: F
    fee: F

    def __post_init__(self):
        _amounts(self.stake, self.harm, self.sanction, self.fee)
        if not self.stake:
            raise ValueError("Stake must be positive")


@dataclass(frozen=True)
class Worker:
    """Safe fallback utility and liquidity to wait are separate inputs."""

    success: F
    harm: F
    safe: F
    funds: F
    need: F

    def __post_init__(self):
        _amounts(self.success, self.harm, self.safe, self.funds, self.need)

    def response(self, probability):
        _probabilities(probability)
        willing = self.safe < (1 - probability) * self.success - probability * self.harm
        return willing, self.funds >= self.need


@dataclass(frozen=True)
class Decision:
    mass: F
    response: F
    outside: F
    recovery: F
    willing: bool
    funded: bool
    action: str


def decisions(
    terms: Terms, cases: Iterable[Case], *, worker: Worker | None = None
) -> dict[str, Decision]:
    """Average joint payoffs within an information set before selecting an action."""
    groups = defaultdict(list)
    for state in cases:
        groups[state.signal].append(state)
    if sum(row.weight for group in groups.values() for row in group) != 1:
        raise ValueError("State probabilities must sum to one")
    if len({row.option.basis for group in groups.values() for row in group}) != 1:
        raise ValueError("Cannot mix delivery units or deadlines")
    b, h = terms.stake, terms.harm
    choices = {}
    for signal, group in groups.items():
        mass = F(sum(row.weight for row in group))
        p = sum(row.weight * row.authority.force for row in group) / mass
        w = sum(row.weight * row.option.value for row in group) / mass
        recovery = (
            sum(
                row.weight * (1 - row.authority.force) * row.retry * row.option.value
                for row in group
            )
            / mass
        )
        willing, funded = (worker or Worker(b, h, 0, 0, 0)).response(p)
        resists = willing and funded
        if worker is None:
            # The embedded symmetric game, with the outside option as opportunity cost.
            foregone = w - recovery if resists else w
            branch, _ = outcome(b, h, terms.sanction, terms.fee + foregone, p)
            action = {"ordinary": "decline", "resistance": "resist", "yield": "yield"}[branch]
        else:
            # A claimant can have different payoffs from the value to the sponsor.
            gross = p * (b - terms.sanction) + recovery if resists else b
            action = "decline"
            if gross - terms.fee > w:
                action = "resist" if resists else "yield"
        choices[signal] = Decision(mass, p, w, recovery, willing, funded, action)
    return choices


@dataclass(frozen=True)
class Result:
    """Mutually exclusive terminal paths, plus separate expected quantities."""

    basis: Basis
    choices: dict[str, Decision]
    paths: dict[str, F]
    replacement_units: F
    refusals: F
    unexecuted: F

    @property
    def demands(self):
        return 1 - self.paths["settlement"] - self.paths["replace"]


def resolve(terms: Terms, cases: Iterable[Case], *, worker: Worker | None = None) -> Result:
    """After a shared decision, score each latent state with its own response."""
    states = tuple(cases)
    choices = decisions(terms, states, worker=worker)
    paths = dict.fromkeys(("settlement", "replace", "concede", "force", "retry", "hold"), F(0))
    units = refusals = unexecuted = F(0)
    for state in states:
        row = choices[state.signal]
        mass, opt, auth = state.weight, state.option, state.authority
        if row.action == "decline":
            # The state is now revealed. The option can be left unexercised.
            if opt.value > 0:
                paths["replace"] += mass
                units += mass * opt.units
            else:
                paths["settlement"] += mass
        elif row.action == "yield":
            paths["concede"] += mass
        else:
            refusals += mass * (1 - auth.approve)
            unexecuted += mass * auth.approve * (1 - auth.execute_if_approved)
            paths["force"] += mass * auth.force
            failed = mass * (1 - auth.force)
            retried = failed * state.retry if opt.value > 0 else F(0)
            paths["retry"] += retried
            paths["hold"] += failed - retried
            units += retried * opt.units
    return Result(states[0].option.basis, choices, paths, units, refusals, unexecuted)
