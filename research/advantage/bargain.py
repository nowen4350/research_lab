"""Two small games. Counterfactual payoffs in a common scale, never fitted."""

from dataclasses import asdict, dataclass
from fractions import Fraction as Q
from itertools import product

from research.leverage.games import dispute

PROJECTS = ("idle", "bridge", "shield")


def menu(income, benefit, price=1):
    """Nonnegative fees. A supplier indifferent about a requested project takes it."""
    if len(income) != len(benefit) or not income or price < 0:
        raise ValueError("check project menu")
    opportunity = max(income)
    fees = [opportunity - r for r in income]
    merit = [v + price * r for v, r in zip(benefit, income, strict=True)]
    net = [m - price * opportunity for m in merit]
    return {
        "opportunity": opportunity,
        "fees": fees,
        "net": net,
        "best": [i for i, v in enumerate(net) if v == max(net)],
    }


def choices(h, t, payer=0, saving=0):
    """All dollar-like amounts are multiplied by t to avoid fractions."""
    if not t > 0 or not 0 <= h <= t or not 0 <= payer <= 4 or not 0 <= 2 * saving <= 3 * t:
        raise ValueError("invalid weights, burden or saving")
    games = [dispute(4, 1, a, 3, 0, 6, u, -1) for a, u in ((7, 5), (3 + payer, 4), (1, 2))]
    before = [4 * row["backing"] - row["realized_loss"] for row in games]
    cost = [0, 3 * t - 2 * saving, 3 * t - saving]
    income = [4 * h * row["continued"] - bill for row, bill in zip(games, cost, strict=True)]
    benefit = [h * (v - before[0]) for v in before]
    result = menu(income, benefit)
    result["best"] = [PROJECTS[i] for i in result["best"]]
    return {
        "hits": h,
        "denominator": t,
        "buyer_burden": payer,
        "saving": saving,
        "cost": cost,
        "income": income,
        "benefit": benefit,
        "pressure": [row["continued"] for row in games],
        **result,
    }


@dataclass(frozen=True)
class Market:
    years: int
    buffer: int
    burn: int
    normal: int
    cost: int
    prize: int

    def __post_init__(self):
        if self.cost <= 0 or min(asdict(self).values()) < 0:
            raise ValueError("positive discount cost and nonnegative state required")

    def limit(self):
        return min(self.years, max(0, (self.prize - 1) // self.cost))

    def minimum(self):
        return max(0, self.limit() * self.burn - self.buffer)

    def first(self, fund=0):
        if self.burn == 0:
            return None
        n = (self.buffer + fund) // self.burn + 1
        return n if n <= self.limit() else None

    def schedule(self, periods: int):
        """Divide each year into equal ticks. Return support in original units."""
        if periods < 1:
            raise ValueError("empty calendar")
        return Q(
            Market(
                self.years * periods,
                self.buffer * periods,
                self.burn,
                self.normal,
                self.cost,
                self.prize * periods,
            ).minimum(),
            periods,
        )

    def continuous(self):
        span = min(self.years, Q(self.prize, self.cost))
        return max(Q(), span * self.burn - self.buffer)


def campaign(h, t, years=5, burn=3, commercial=8):
    """The public stakes are 3 to the incumbent and 5 to the buyer in stress."""
    if not 0 <= h <= t or t <= 0:
        raise ValueError("invalid stress weight")
    m = Market(years, 11 * t, burn * t, t, 2 * t, commercial * t + 3 * h)
    at_stake = 5 * h
    choices = {
        "annual": m.minimum(),
        "quarterly": m.schedule(4),
        "monthly": m.schedule(12),
        "divisible": m.continuous(),
    }
    return {
        "hits": h,
        "denominator": t,
        "market": asdict(m),
        "first": m.first(),
        "limit": m.limit(),
        "buyer_value": at_stake,
        "support": {k: str(v) for k, v in choices.items()},
        "survive": {k: (v == 0 or v < at_stake) for k, v in choices.items()},
        "annual_line": m.minimum() == 0 or m.minimum() < 10 * at_stake,
    }


def enumerate_menu(income, benefit, price):
    """Search whole fee schedules, including positive fees on rejected choices."""
    maximum = max(income) - min(income) + 1
    candidates = []
    for fees in product(range(maximum + 1), repeat=len(income)):
        pay = [x + f for x, f in zip(income, fees, strict=True)]
        for i, w in enumerate(pay):
            if w == max(pay):
                candidates.append((i, fees[i], benefit[i] - price * fees[i]))
    return (
        [min(f for j, f, _ in candidates if j == i) for i in range(len(income))],
        max(v for _, _, v in candidates),
        (maximum + 1) ** len(income),
    )


def discounted(m: Market, fund: int, path):
    """Play the years until the first missed cash payment. No foreknowledge by the line."""
    cash = m.buffer + fund
    paid = 0
    for discount in path:
        if discount:
            paid += m.cost
            cash -= m.burn
        else:
            cash += m.normal
        if cash < 0:
            return m.prize - paid
    return -paid


def verify():
    schedules = paths = menus = markets = 0
    for r in product(range(-2, 3), repeat=2):
        for v in product((-1, 0, 3), repeat=2):
            for price in [0, 1, 2]:
                income = (0, *r)
                value = (0, *v)
                fees, best, n = enumerate_menu(income, value, price)
                result = menu(income, value, price)
                if fees != result["fees"] or best != max(result["net"]):
                    raise AssertionError("compare reservation values")
                menus += 1
                schedules += n
    for row in product(range(6), range(4), range(4), [0, 2], [1, 3], range(9)):
        m = Market(*row)
        markets += 1
        for fund in range(m.years * m.burn + 2):
            profits = [discounted(m, fund, p) for p in product([False, True], repeat=m.years)]
            paths += len(profits)
            first = m.first(fund)
            best = m.prize - m.cost * first if first is not None else 0
            if max(profits) != best or (best <= 0) != (m.minimum() <= fund):
                raise AssertionError("calendar threshold")
        for freq in [1, 4, 12]:
            if not 0 <= m.continuous() - m.schedule(freq) <= Q(m.burn, freq):
                raise AssertionError("time grid")
    return {"menus": menus, "schedules": schedules, "markets": markets, "paths": paths}


def line_case(extra):
    """One more unit of accepted capacity at B, up to the software limit."""
    a0, b0 = 20 * min(10, 5), 10 * min(6, 5)
    a1, b1 = 20 * min(10, 15), min(60 + extra, 150)
    loss = max(0, 67 - b1)
    contest = dispute(4, 1, loss, 3, 0, 6, 2 + loss // 2, -1)
    return {
        "extra": extra,
        "accepted": [a1, b1],
        "margin_income": [a1, 3 * b1],
        "a_relative_gain": a1 * b0 > a0 * b1,
        "a_relative_loss": a1 * b0 < a0 * b1,
        "uncovered": loss,
        "starts": contest["starts"],
        "backing": contest["backing"],
        "buyer": 4 * contest["backing"] - contest["realized_loss"],
    }


def shift():
    cases = [line_case(i) for i in range(91)]
    return {
        "prior_accepted": [100, 50],
        "prior_margin_income": [300, 150],
        "cutoffs": [
            min(r["extra"] for r in cases if r["backing"]),
            min(r["extra"] for r in cases if not r["starts"]),
            min(r["extra"] for r in cases if r["a_relative_loss"]),
        ],
        "examples": [cases[i] for i in [0, 2, 3, 4, 6, 40, 41]],
    }


def ties():
    """Pressure at zero net gain is an alternate convention.
    In a separate variant the buyer funds when benefit equals cost."""
    variants = {}
    for h in (0, 2, 6, 7, 8):
        m = Market(5, 110, 30, 10, 20, 80 + 3 * h)
        at_zero = max(0, min(m.years, m.prize // m.cost) * m.burn - m.buffer)
        grant = m.minimum()
        variants[str(h)] = {
            "rival_indifferent_acts": at_zero,
            "ordinary": grant,
            "buyer_indifferent_funds": grant <= 5 * h,
            "buyer_strict": grant == 0 or grant < 5 * h,
        }
    return variants


def coexist(a, b, c, floor, limit, demand, tolerance):
    """B output interval for deterrence while A share rises. Inclusive integer endpoints."""
    if min(a, b, c) <= 0 or min(floor, limit, demand, tolerance) < 0:
        raise ValueError("check exposure and volume")
    least = max(floor, demand - tolerance)
    most = min(limit, (c * b - 1) // a)
    return [least, most] if least <= most else []


def resolution():
    """Stress the order size against backward induction at every accepted volume."""
    comparisons = 0
    examples = {}
    for size in range(161):
        compatible = []
        for output in range(60, 151):
            loss = max(0, size - output)
            response = dispute(4, 1, loss, 3, 0, 6, 2 + loss // 2, -1)
            comparisons += 1
            if not response["starts"] and 100 * output < 200 * 50:
                compatible.append(output)
        r = coexist(100, 50, 200, 60, 150, size, 3)
        if compatible != (list(range(r[0], r[1] + 1)) if r else []):
            raise AssertionError("check the deterrence region")
        if size in (60, 67, 100, 102, 103):
            examples[str(size)] = r
    return {
        "decisions": comparisons,
        "examples": examples,
        "unknown_tolerance": [coexist(100, 50, 200, 60, 150, 67, i) for i in range(5)],
    }


def record():
    return {
        "options": list(PROJECTS),
        "ties": ties(),
        "shift": shift(),
        "region": resolution(),
        "unreimbursed": [choices(i, 20) for i in [12, 13, 15, 16, 20]],
        "buyer_pays": [choices(4, 4, d) for d in range(5)],
        "automation": [choices(4, 4, 1, x) for x in range(7)],
        "steps": [campaign(i, 10) for i in range(11)],
        "slower": campaign(7, 10, years=6, burn=2),
        "faster": campaign(7, 10, years=3),
        "no_pressure_value": campaign(0, 10),
        "more_commercial_value": campaign(0, 10, commercial=11),
        "verification": verify(),
    }
