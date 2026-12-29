"""One finishing campaign. Rights to bid precede bids, bids precede fulfillment."""

from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

from world_kernel import probabilities


@dataclass(frozen=True)
class Plant:
    # One bundle contains this buyer's complete, matched recipe for ONE vehicle.
    incoming: tuple[int, ...]
    orders: tuple[int, ...]
    slots: tuple[int, ...]
    opening: int = 0
    margin: int = 1

    def __post_init__(self):
        if not self.orders or not len(self.orders) == len(self.incoming) == len(self.slots):
            raise ValueError("Unaligned production calendar")
        quantities = (*self.incoming, *self.orders, *self.slots, self.opening, self.margin)
        if any(type(x) is not int or x < 0 for x in quantities):
            raise ValueError("Expected nonnegative integral quantities and contributions")

    def calls(self):
        return tuple(map(min, self.orders, self.slots))

    def build(self, arrival=None, bundles=0):
        """Orders expire. No speculation in finished stock. Only current information is used."""
        stock = self.opening
        made = []
        for t, (receipt, due) in enumerate(zip(self.incoming, self.calls(), strict=True)):
            stock += receipt + (bundles if t == arrival else 0)
            made.append(min(stock, due))
            stock -= made[-1]
        return Output(tuple(made), stock)


class Output(NamedTuple):
    made: tuple[int, ...]
    remaining: int

    @property
    def total(self):
        return sum(self.made)


@dataclass(frozen=True)
class Run:
    plant: Plant
    arrival: int | None
    bundles: int

    def __post_init__(self):
        if self.arrival is not None and (type(self.arrival) is not int or self.arrival < 0):
            raise ValueError("Bad arrival")
        if type(self.bundles) is not int or self.bundles < 0:
            raise ValueError("Bad campaign")

    def ceiling(self):
        """One matched bundle can save at most one sale. No service after the horizon."""
        if self.arrival is None or self.arrival >= len(self.plant.orders):
            return 0
        return self.bundles * self.plant.margin

    def no_later(self, other):
        """Same baseline and same lot. No spoilage, holding cost or overflow."""
        return (
            self.plant == other.plant
            and self.bundles == other.bundles
            and self.arrival is not None
            and other.arrival is not None
            and self.arrival <= other.arrival
        )

    def floor(self, prefix):
        """Use total calls and receipts plus a lower bound on service before the lot.

        After arrival the extra stock survives until used. By the horizon any
        baseline shortfall AFTER arrival, up to the lot size, consumes it.
        Even giving the baseline every receipt, at most total supply less
        known early service remains to answer the later calls.
        """
        if not self.ceiling():
            return 0
        p, t = self.plant, self.arrival
        calls = p.calls()
        early = min(calls[0], p.opening + p.incoming[0]) if prefix and t else 0
        remaining = p.opening + sum(p.incoming) - early
        return min(self.bundles, max(0, sum(calls[t:]) - remaining)) * p.margin

    def value(self, dispatch=Plant.build):
        if not self.ceiling():
            return 0
        p = self.plant
        return p.margin * (dispatch(p, self.arrival, self.bundles).total - dispatch(p).total)


@dataclass(frozen=True)
class Lot:
    tasks: int
    tasks_per_a: int
    tasks_per_b: int
    ready_a: tuple[int | None, ...]
    ready_b: int | None

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in (self.tasks_per_a, self.tasks_per_b)):
            raise ValueError("A recipe requires positive line time")
        if type(self.tasks) is not int or self.tasks < 0 or not self.ready_a:
            raise ValueError("Missing menu or invalid line size")
        for t in (*self.ready_a, self.ready_b):
            if t is not None and (type(t) is not int or t < 0):
                raise ValueError("Invalid lead time")

    def runs(self, a: Plant, b: Plant, slip: int | None):
        """Potential deliveries. The same failure or delay applies to either winner."""
        if len(a.orders) != len(b.orders):
            raise ValueError("Different calendars")
        if slip is not None and (type(slip) is not int or slip < 0):
            raise ValueError("Invalid delay")

        def run(plant, t, cost):
            arrival = None if t is None or slip is None else t + slip
            return Run(plant, arrival, self.tasks // cost)

        options = tuple(run(a, t, self.tasks_per_a) for t in self.ready_a)
        return Leaf(options, run(b, self.ready_b, self.tasks_per_b))


class Leaf(NamedTuple):
    options: tuple[Run, ...]
    rival: Run

    def values(self, dispatch=Plant.build):
        return tuple(r.value(dispatch) for r in self.options)


class Sale(NamedTuple):
    winner: str
    price: Fraction


def clear(a, b):
    """One nontransferable right. B has priority at a positive tie."""
    if any(type(x) not in (int, Fraction) or x < 0 for x in (a, b)):
        raise ValueError("Expected exact nonnegative bids")
    if a > b:
        return Sale("A", b)
    if b:
        return Sale("B", a)
    return Sale("none", Fraction())


class Outcome(NamedTuple):
    a: Output
    b: Output
    net_a: Fraction
    net_b: Fraction
    displaced: int | None


def settle(leaf: Leaf, action: int, fee, sale: Sale):
    """Dispatch only the winner. Compare units displaced against A abstaining."""
    a, b = leaf.options[action], leaf.rival
    absent_a, absent_b = a.plant.build(), b.plant.build()
    won_b = b.plant.build(b.arrival, b.bundles)
    built_a = a.plant.build(a.arrival, a.bundles) if sale.winner == "A" else absent_a
    built_b = won_b if sale.winner == "B" else absent_b
    return Outcome(
        built_a,
        built_b,
        a.plant.margin * (built_a.total - absent_a.total)
        - fee
        - (sale.price if sale.winner == "A" else 0),
        b.plant.margin * (built_b.total - absent_b.total)
        - (sale.price if sale.winner == "B" else 0),
        won_b.total - built_b.total if sale.winner == "A" else 0,
    )


class Auction(NamedTuple):
    bids: tuple[Fraction, Fraction]
    sale: Sale
    paths: dict[str, Outcome]
    net: Fraction


def auction(group: dict[str, Leaf], weights, action, fee):
    """One public signal. Use the common conditional law BEFORE seeing the hidden row."""
    if set(weights) - group.keys():
        raise ValueError("Unknown hidden path")
    law = probabilities(weights)
    a = sum(p * group[h].options[action].value() for h, p in law.items())
    b = sum(p * group[h].rival.value() for h, p in law.items())
    sale = clear(a, b)
    paths = {h: settle(group[h], action, fee, sale) for h in law}
    return Auction((a, b), sale, paths, sum(p * paths[h].net_a for h, p in law.items()))


class Entry(NamedTuple):
    action: int
    entered: bool
    sale: Sale
    outcome: Outcome


def entry_game(leaf, fees, cost, first):
    """A point forecast with observable commitments and costly entry by B.

    Solve both moves backward. B stays out and A takes the earlier menu item
    on indifference. Displacement here must compare *two* equilibrium paths.
    """
    if len(fees) != len(leaf.options) or cost < 0 or first not in ("A", "B"):
        raise ValueError("Invalid entry game")
    values, b = leaf.values(), leaf.rival.value()
    replies = []
    for i, fee in enumerate(fees):
        pair = []
        for enter in (False, True):
            sale = clear(values[i], b if enter else 0)
            result = settle(leaf, i, fee, sale)
            after = result._replace(net_b=result.net_b - enter * cost, displaced=None)
            pair.append(Entry(i, enter, sale, after))
        replies.append(pair)

    def a(e):
        return e.outcome.net_a

    def b_pay(e):
        return e.outcome.net_b

    if first == "A":
        return max((max(pair, key=b_pay) for pair in replies), key=a)
    return max((max(column, key=a) for column in zip(*replies, strict=True)), key=b_pay)
