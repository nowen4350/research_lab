"""Compare the value of a feasible fallback before and after removing build cost.

Values refer to one fixed horizon. No inferred prices, country behavior or probabilities.
"""

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Work:
    benefit: int
    build: int
    run: int
    slots: int
    review: int

    def __post_init__(self):
        if min(vars(self).values()) < 0 or self.run == 0 or self.slots == 0:
            raise ValueError("Expected nonnegative costs and paid execution")


def value(jobs, capacity, review, free):
    """Choose a subset of independent indivisible uses. Refuse ties with inactivity."""
    if not jobs or min(capacity, review) < 0:
        raise ValueError("Check projects and capacities")
    choices = []
    for mask in product((0, 1), repeat=len(jobs)):
        use = [j for j, k in zip(jobs, mask, strict=True) if k]
        slots = sum(j.slots for j in use)
        if slots > capacity or sum(j.review for j in use) > review:
            continue
        gain = sum(j.benefit - j.run - (0 if free else j.build) for j in use)
        choices.append((gain, -slots, -len(use), mask))
    gain, neg, _, plan = max(choices)
    return {
        "value": gain,
        "slots": -neg,
        "adopt": list(plan),
        "execution_bill": sum(j.run * k for j, k in zip(jobs, plan, strict=True)),
    }


REFUSAL, DENIAL_COST, ASK_COST, PRIZE = 6, 2, 1, 4


def response(loss, refusal=REFUSAL, cost=DENIAL_COST, ask=ASK_COST, prize=PRIZE, *, benefit=None):
    """Public payoffs, perfect information. Buyer concedes on strict improvement only.
    By default the controller values disruption at the measured loss, pays cost if it acts and
    pays ask for initiating. The buyer avoids loss by paying 'refusal' to concede.
    Ties mean no action at each node.
    """
    if benefit is None:
        benefit = loss
    if min(loss, refusal, cost, ask, prize, benefit) < 0:
        raise ValueError("Negative harm, cost or prize")
    credible = benefit > cost
    yields = credible and loss > refusal
    payoff = prize if yields else max(0, benefit - cost)
    if payoff <= ask:
        return "no_demand"
    return "concession" if yields else "denial"


def book(jobs, with_access, review):
    if with_access < 1:
        raise ValueError("Need an optional slot")
    results = {"projects": [vars(w) for w in jobs], "available": with_access, "review": review}
    for free, regime in enumerate(["priced", "free"]):
        yes = value(jobs, with_access, review, free)
        no = value(jobs, with_access - 1, review, free)
        loss = yes["value"] - no["value"]
        results[regime] = {
            "with": yes,
            "without": no,
            "loss": loss,
            "outcome": response(loss),
            "high_refusal": response(loss, refusal=14),
            "expensive_to_act": response(loss, cost=12),
            "no_value_from_harm": response(loss, benefit=0),
        }
    return results


def offers():
    # Existing two-slot process earns ten. The newly feasible one-slot workflow
    # still pays two per execution. At two slots they cannot be run together.
    old = Work(12, 0, 2, 2, 1)
    new = Work(14, 16, 2, 1, 1)
    small = Work(6, 8, 2, 1, 1)
    return {
        "uptake": book([new], 1, 1),
        "limited": book([small], 1, 1),
        "time_also_missing": book([new], 1, 0),
        "displacement": book([old, new], 2, 2),
        "both_fit": book([old, new], 3, 2),
    }


@dataclass(frozen=True)
class Uses:
    # Up to 100 different workflows, each with up to twelve requests.
    workflows: int = 100
    requests: int = 12
    gross: int = 10
    execution: int = 2
    build: int = 120
    deployment: int = 32
    minutes: int = 2

    def solve(self, runtime, time):
        if (
            min(*vars(self).values(), runtime, time) < 0
            or min(self.minutes, self.requests, self.execution) < 1
        ):
            raise ValueError("Check usage and costs")
        available = min(runtime, time // self.minutes)
        best = (0, 0, 0)
        for tools in range(1, self.workflows + 1):
            units = min(available, tools * self.requests)
            surplus = (self.gross - self.execution) * units - (self.build + self.deployment) * tools
            best = max(best, (surplus, -tools, units))
        net, neg, qty = best
        return {
            "requests": qty,
            "tools": -neg,
            "value": net,
            "run_bill": qty * self.execution,
            "uses_minutes": qty * self.minutes,
        }


LIMITS = {
    "base": (900, 1200),
    "more_time": (900, 2400),
    "more_compute": (1200, 1200),
    "more_both": (1200, 2400),
    "one_extra_task": (901, 1202),
}


def software():
    result = {}
    for label, app in [
        ("priced", Uses()),
        ("free", Uses(build=0)),
        ("deployment_free_too", Uses(build=0, deployment=0)),
        ("costly_runtime", Uses(build=0, execution=8)),
    ]:
        result[label] = {"inputs": vars(app)}
        for name, (runtime, minutes) in LIMITS.items():
            result[label][name] = app.solve(runtime, minutes)
    return result


def food_cost(pay, labor_saved_pct, waste_cost, waste_saved_pct, operating, pass_pct):
    """Cents per original sales dollar. Use disjoint payroll and recoverable purchases."""
    if (
        min(pay, waste_cost, operating) < 0
        or pay + waste_cost > 100
        or not all(0 <= v <= 100 for v in (labor_saved_pct, waste_saved_pct, pass_pct))
    ):
        raise ValueError("Expected percentages and distinct food cost shares")
    labor = pay * labor_saved_pct / 100
    material = waste_cost * waste_saved_pct / 100
    total = labor + material - operating
    return {
        "labor": round(labor, 4),
        "material": round(material, 4),
        "net": round(total, 4),
        "price_cut": round(total * pass_pct / 100, 4),
    }


def meals(accounts):
    cases = {}
    for label, account, area, rate in [
        ("counter", "Food at limited-service restaurants", "Food services", 30),
        ("home", "Food at home", "Food retail", 14.8),
    ]:
        pay = accounts[account]["pay_by_industry"][area]
        cases[label] = {
            "labor_tenth": food_cost(pay, 10, 0, 0, 0, 100),
            "waste_only": food_cost(pay, 0, 3, rate, 0.5, 50),
            "combined": food_cost(pay, 5, 3, rate, 0.5, 50),
            "no_hours_released": food_cost(pay, 0, 3, rate, 1, 50),
        }
    return cases


def firm_cost(items):
    output = {}
    for k, company in items.items():
        revenue, service, research, profit = [
            company[tag] for tag in ("revenue", "cost_of_revenue", "rd", "operating_income")
        ]
        if min(revenue, service, research) <= 0 or research + service + profit > revenue:
            raise ValueError("Check reported operating costs")
        output[k] = {
            "cost_of_revenue_pct": round(100 * service / revenue, 3),
            "rd_pct": round(100 * research / revenue, 3),
            "operating_margin_pct": round(100 * profit / revenue, 3),
            "margin_if_all_rd_removed_pct": round(100 * (profit + research) / revenue, 3),
            "remaining_expenses_pct": round(100 * (revenue - profit - research) / revenue, 3),
        }
    return output
