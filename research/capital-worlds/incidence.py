"""One-period competitive assignment, rationed wages and two-country accounts."""

import argparse
import json
from dataclasses import astuple, dataclass, replace
from math import exp, expm1, isclose, isfinite, log, log1p, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "incidence.json"
EVIDENCE = HERE / "incidence-evidence.json"


@dataclass(frozen=True)
class Economy:
    """Y is the numeraire. The initial wage, Y endowment and labor force are one each."""

    human: float = 0.2  # Hours left per assisted unit, a
    cost: float = 0.001  # Recurring Y per replaced hour, t
    slots: float = 5.1  # Installed productive slots, H
    expansion: float = 0.0  # Extra slots supplied per unit of slot rent
    sigma: float = 1.0  # Consumer elasticity
    outside: float = 0.35  # Y per hour at the fallback job
    floor: float = 0.0  # Minimum legal pay in Y

    def __post_init__(self):
        if not (
            all(map(isfinite, astuple(self)))
            and 0 < self.human <= 1
            and self.cost >= 0
            and self.slots > 1
            and self.expansion >= 0
            and self.sigma > 0
            and 0 < self.outside < 1
            and 0 <= self.floor < 1
        ):
            raise ValueError("Invalid economy")

    @property
    def run(self):
        return self.cost * (1 - self.human)


def deflator(price, sigma):
    """Equal-weight CES cost index relative to prices (1, 1), continuous at sigma = 1."""
    power = 1 - sigma
    if power == 0:
        return price**0.5
    return exp(log1p(expm1(power * log(price)) / 2) / power)


@dataclass(frozen=True)
class Outcome:
    old: float
    assisted: float
    moved: float
    idle: float
    y: float
    price: float
    wage: float
    rent: float
    building: float
    index: float

    @property
    def x(self):
        return self.old + self.assisted

    @property
    def payroll(self):
        return self.wage * (1 - self.idle)

    @property
    def slot_income(self):
        return self.rent * self.x - self.building

    @property
    def workers(self):
        return self.payroll / self.index

    @property
    def owners(self):
        return (1 + self.slot_income) / self.index

    @property
    def consumption(self):
        return (self.price * self.x + self.y) / self.index


def orders(e, intercept, slope, unit):
    """Clear X and Y on the frontier Y = intercept - slope X - construction."""
    labor_limit = 1 / e.human
    demand = intercept / (slope + unit**e.sigma)
    h, eta = e.slots, e.expansion
    if demand <= min(h, labor_limit):
        # Demand determines X. Subtracting two large flows to get tiny Y loses precision.
        return demand, demand * unit**e.sigma, unit, 0, 0

    x = min(h, labor_limit)
    marginal = 0
    if eta and h < min(demand, labor_limit):
        # Solving for rent directly avoids cancellation when capacity is nearly fixed.
        def excess(rent):
            quantity = h + eta * rent
            cost = eta * rent**2 / 2
            return intercept - slope * quantity - cost - quantity * (unit + rent) ** e.sigma

        at_limit = (labor_limit - h) / eta
        if excess(at_limit) >= 0:
            x, marginal = labor_limit, at_limit
        else:
            lo, hi = 0, at_limit
            # The rent cannot exceed the demand price at installed capacity.
            hi = min(hi, ((intercept - slope * h) / h) ** (1 / e.sigma))
            for _ in range(64):
                mid = (lo + hi) / 2
                if excess(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            marginal = (lo + hi) / 2
            x = h + eta * marginal
            price = unit + marginal
            return x, x * price**e.sigma, price, marginal, eta * marginal**2 / 2

    cost = eta * marginal**2 / 2
    y = intercept - slope * x - cost
    return x, y, (y / x) ** (1 / e.sigma), marginal, cost


def solve(e, labor_split=0.5):
    """At simultaneous hard limits labor_split assigns a share of residual value to labor."""
    if not 0 <= labor_split <= 1:
        raise ValueError("Invalid rent split")
    a, t, h = e.human, e.cost, e.slots
    if a == 1 or t >= 1:
        result = Outcome(1, 0, 0, 0, 1, 1, 1, 0, 0, 1)
        verify(e, result)
        return result

    # Below the switch wage t, the old technique undercuts the assisted one.
    # At equality keep as much old work as needed for full employment.
    mobile = e.outside >= e.floor
    wage_min = max(e.outside, e.floor, t)
    mixed = wage_min == t
    fallback = e.outside if mobile else 0
    intercept = 1 + (t if mixed else fallback)
    slope = t if mixed else e.run + a * fallback
    unit = e.run + a * wage_min
    labor_limit = 1 / a
    x, y, price, marginal, building = orders(e, intercept, slope, unit)

    assisted = (x - 1) / (1 - a) if mixed and x < labor_limit else x
    free = 0 if mixed or x == labor_limit else 1 - a * x
    moved, idle = (free, 0) if mobile else (0, free)
    residual = max(0, price - unit - marginal)
    split = 0
    if x == labor_limit:
        split = labor_split if h == labor_limit and not e.expansion else 1
    wage = wage_min + split * residual / a
    rent = marginal + (1 - split) * residual
    result = Outcome(
        x - assisted,
        assisted,
        moved,
        idle,
        y,
        price,
        wage,
        rent,
        building,
        deflator(price, e.sigma),
    )
    verify(e, result)
    return result


def verify(e, r):
    """Check clearing, zero profit for active techniques and no profitable deviation."""
    if min(astuple(r)) < -1e-9 or not all(map(isfinite, astuple(r))):
        raise ArithmeticError("Invalid price or quantity")
    w, p, rent = r.wage, r.price, r.rent
    if (
        min(
            w - e.floor,
            w - e.outside,
            w + rent - p,
            e.human * w + e.run + rent - p,
            e.slots + e.expansion * rent - r.x,
        )
        < -1e-9
    ):
        raise ArithmeticError("Profitable deviation or infeasible supply")
    residuals = {
        "hours": r.old + e.human * r.assisted + r.moved + r.idle - 1,
        "Y": r.y + r.assisted * e.run + r.building - 1 - e.outside * r.moved,
        "slots": rent * (e.slots + e.expansion * rent - r.x),
        "building": r.building - e.expansion * rent**2 / 2,
        "old": r.old * (p - w - rent),
        "assisted": r.assisted * (p - e.human * w - e.run - rent),
        "outside": r.moved * (w - e.outside),
        "rationing": r.idle * (w - e.floor),
        "demand": r.x * p**e.sigma - r.y,
        "budget": r.workers + r.owners - r.consumption,
    }
    for label, error in residuals.items():
        if not isclose(error, 0, abs_tol=1e-8):
            raise ArithmeticError(f"{label} error {error}")


@dataclass(frozen=True)
class Country:
    """World fractions. Slot production includes the option to expand."""

    labor: float
    resource_site: float
    slot_site: float
    resource_right: float
    slot_right: float

    def __post_init__(self):
        if not all(0 <= share <= 1 for share in astuple(self)):
            raise ValueError("Shares must be in [0,1]")

    def partner(self):
        return Country(*(1 - share for share in astuple(self)))

    def account(self, r):
        wage_bill = self.labor * r.payroll
        rents = self.resource_right + self.slot_right * r.slot_income
        production = wage_bill + self.resource_site + self.slot_site * r.slot_income
        income = wage_bill + rents
        return {
            "real_income": income / r.index,
            "change": income / r.index - self.labor - self.resource_right,
            "net_exports": production - income,
            "worker_gap": max(0, self.labor * r.index - wage_bill),
            "owner_base": rents,
        }


def rounded(values):
    return {key: round(value, 8) for key, value in values.items()}


def budgets(e, share, tax=0):
    """Different Cobb–Douglas tastes in the fixed-slot, mobile-labor regime only."""
    if not (
        0 < share < 1
        and 0 <= tax <= 1
        and e.sigma == 1
        and not e.expansion
        and e.human * e.slots < 1
        and e.floor <= e.outside
        and e.cost < e.outside
    ):
        raise ValueError("Require a binding fixed slot limit and mobile workers")
    x, wage = e.slots, e.outside
    unit = e.run + e.human * wage
    # Spending on X from each unit of gross asset income, including the rebated part.
    weight = (1 - share) * (1 - tax) + share * tax
    price = (share * wage + weight * (1 - unit * x)) / ((1 - weight) * x)
    if price < unit:
        raise ValueError("Slots do not bind at these preferences")
    assets = 1 + (price - unit) * x
    workers = wage + tax * assets
    owners = (1 - tax) * assets
    y = 1 + wage * (1 - e.human * x) - e.run * x
    if not (
        isclose(price * x, share * workers + (1 - share) * owners)
        and isclose(y, (1 - share) * workers + share * owners)
    ):
        raise ArithmeticError("Household demands do not clear")
    return {
        "price": price,
        "workers": workers / price**share,
        "owners": owners / price ** (1 - share),
    }


def cost_boundary(a):
    """At unit elasticity with labor scarce, real pay is one at this run cost."""
    z = (a + sqrt(a * a + 8 * a)) / 4
    return (a - z * z) / (1 - a)


def record(e, r):
    worker_share = r.workers / r.consumption
    return rounded(
        {
            "X": r.x,
            "Y": r.y,
            "worker_X": worker_share * r.x,
            "worker_Y": worker_share * r.y,
            "assisted": r.assisted,
            "execution": e.run * r.assisted,
            "construction": r.building,
            "outside_hours": r.moved,
            "idle": r.idle,
            "price": r.price,
            "index": r.index,
            "slot_income": r.slot_income,
            "real_wage": r.wage / r.index,
            "workers": r.workers,
            "owners": r.owners,
            "world": r.consumption,
            "make_whole_rate": max(0, 1 - r.workers) / r.owners,
        }
    )


def results():
    base = Economy()
    tight = replace(base, slots=4.9)
    fixed = replace(base, slots=2)
    low = replace(base, sigma=0.5)
    cases = {
        "initial": (replace(base, human=1), 0.5),
        "labor": (base, 0.5),
        "slots": (tight, 0.5),
        "tie_low": (replace(base, slots=5), 0),
        "tie_high": (replace(base, slots=5), 1),
        "expand_slow": (replace(tight, expansion=0.5), 0.5),
        "expand_fast": (replace(tight, expansion=1), 0.5),
        "complements": (low, 0.5),
        "floor": (replace(low, floor=0.6), 0.5),
        "execution_078": (replace(base, cost=0.078), 0.5),
        "execution_079": (replace(base, cost=0.079), 0.5),
        "costly": (replace(base, cost=0.6), 0.5),
        "two_slots": (fixed, 0.5),
    }
    rows = {name: record(e, solve(e, share)) for name, (e, share) in cases.items()}
    r = solve(fixed)
    capped = solve(tight)
    tax = (1 - capped.workers) / capped.owners
    h = tight.slots
    free = 1 - tight.human * h
    outside = (free + sqrt(free**2 + 4 * h * (1 - tight.run * h))) / (2 * h)
    countries = {}
    for label, right in (("low", 0.1), ("high", 0.9)):
        us = Country(0.8, 0.5, 0.5, 0.1, right)
        countries[label] = {
            "US": rounded(us.account(r)),
            "China": rounded(us.partner().account(r)),
        }
    return {
        "cases": rows,
        "cost_for_wage_parity": round(cost_boundary(base.human), 8),
        "outside_for_wage_parity": round(outside, 8),
        "assets_for_worker_parity": round((1 - capped.workers) / (capped.owners - 1), 8),
        "spending": {
            f"worker_share_{share}": {
                "untaxed": rounded(budgets(tight, share)),
                "same_tax": rounded(budgets(tight, share, tax)),
            }
            for share in (0.4, 0.5, 0.58, 0.59, 0.6)
        },
        "countries": countries,
        "slot_right_for_income_parity": round(
            (0.8 * (r.index - r.payroll) - 0.1 * (1 - r.index)) / r.slot_income, 8
        ),
        "slot_right_for_balanced_trade": round(0.5 + 0.4 / r.slot_income, 8),
    }


def verify_sources(root):
    from data.evidence import anchors, archived, read

    docs = read(EVIDENCE)["documents"]
    if set(docs) != {"ai-growth", "tasks", "fan"}:
        raise ValueError("Expected three theory sources")
    release = read(HERE.parents[1] / "releases/hosts-v1.json")
    if docs["ai-growth"]["sha256"] != release["files"]["open-capital/work/ai-growth.pdf"]:
        raise ValueError("Expected the hosts-v1 copy")
    probes = 0
    for key, doc in docs.items():
        if doc["path"] != f"office-incidence/v1/{key}.pdf" or doc["format"] != "pdf":
            raise ValueError(f"Unexpected PDF path for {key}")
        path = archived(root, Path(doc["path"]).with_suffix(""), doc)
        anchors(path, doc, compact=True)
        probes += len(doc["checks"])
    return len(docs), probes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with published results")
    parser.add_argument("--root", type=Path, help="also check private PDFs under this directory")
    args = parser.parse_args()
    output = results()
    if not args.check and args.root is None:
        print(json.dumps(output, indent=2, allow_nan=False))
        return
    if output != json.loads(RESULTS.read_bytes()):
        raise ValueError("Changed incidence results")
    print(
        f"{len(output['cases'])} common-demand equilibria, "
        f"{2 * len(output['spending'])} spending cases, "
        "4 country accounts and 5 thresholds matched"
    )
    if args.root is not None:
        docs, probes = verify_sources(args.root)
        print(f"{docs} archived PDFs and {probes} page probes matched")


if __name__ == "__main__":
    main()
