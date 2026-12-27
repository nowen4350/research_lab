"""Connect two production models to the same bargaining problem."""

import argparse
import json
from dataclasses import asdict, dataclass, replace
from fractions import Fraction as F
from importlib import import_module
from pathlib import Path

from research.leverage.dispute import Authority, Basis, Capacity, Case, Terms, Worker, resolve

worlds = import_module("research.productive-capacity.worlds")
emergency = import_module("research.productive-capacity.emergency")
HERE = Path(__file__).parent
RESULT = HERE / "outside.json"


@dataclass(frozen=True)
class Shift:
    free_code: bool
    reviewers: int
    kits: int
    prior: int
    eligible: int

    def run(self):
        """From an empty queue, one configuration plus a kit yields one installation."""
        if type(self.free_code) is not bool or any(
            type(x) is not int or x < 0
            for x in (self.reviewers, self.kits, self.prior, self.eligible)
        ):
            raise ValueError("Expected a coding regime and nonnegative whole counts")
        queue = worlds.organization(days=1, free_code=self.free_code, reviewers=self.reviewers)
        released = queue["delivered"]
        installed, waiting, stock = next(worlds.commissioned([released], [self.kits]))
        capacity = Capacity(Basis("working installation", 1), installed, self.prior, self.eligible)
        return capacity, {
            "released": released,
            "upstream_backlog": queue["backlog"],
            "awaiting_kits": waiting,
            "unused_kits": stock,
            "installed": installed,
            "prior_served": min(self.prior, installed),
            "available": capacity.available,
        }


@dataclass(frozen=True)
class Factory:
    """Convert the existing labor schedule to complete interchangeable lots."""

    plan: str
    days: int
    post_days_per_lot: int
    prior: int
    eligible: int

    def run(self):
        if type(self.days) is not int or self.days not in (30, 60, 90, 180):
            raise ValueError("Select a saved deadline")
        size = self.post_days_per_lot
        if type(size) is not int or size <= 0:
            raise ValueError("Specify a positive lot size in post-days")
        book = HERE.parent / "productive-capacity" / "labor180.json"
        plans = json.loads(book.read_text(), parse_float=F)["scenarios"]
        item = plans[self.plan]
        rebuilt = emergency.result(emergency.Plan(**item["plan"]))

        def work(record):
            if self.days == 180:
                return record["post_days"]
            return record["post_days_by"][str(self.days)]

        accepted = work(item["rush"])
        if F(str(work(rebuilt))) != accepted:
            raise ValueError("The training model and its saved output disagree")
        lots, remainder = divmod(accepted, size)
        basis = Basis(f"lot of {size} accepted post-days", self.days)
        capacity = Capacity(basis, lots, self.prior, self.eligible)
        return capacity, {
            "accepted_post_days": accepted,
            "incomplete_post_days": remainder,
            "whole_lots": lots,
            "prior_served": min(self.prior, lots),
            "available": capacity.available,
        }


def baseline():
    game = json.loads((HERE / "collective.json").read_text())["game"]
    expensive, cheap, strong, _ = game["cases"]
    terms = Terms(game["stake"], game["harm"], game["sanction"], cheap["cost"])
    return terms, expensive["cost"], F(cheap["p"]), F(strong["p"])


def _encode(value):
    if isinstance(value, F):
        return value.numerator if value.denominator == 1 else str(value)
    raise TypeError(f"Unsupported result {type(value)}")


def simulate(terms, states, *, worker=None):
    """A common signal means the parties cannot distinguish those rows yet."""
    inputs, cases = [], []
    for shift, margin, activation, case in states:
        capacity, flow = shift.run()
        opt = capacity.price(margin, activation)
        cases.append(Case(option=opt, **case))
        inputs.append(
            {
                "shift" if isinstance(shift, Shift) else "factory": asdict(shift),
                "margin": margin,
                "activation": activation,
                "case": asdict(cases[-1]),
                "flow": flow,
            }
        )
    result = resolve(terms, cases, worker=worker)
    return {
        "terms": asdict(terms),
        "worker": asdict(worker) if worker else None,
        "states": inputs,
        "demands": result.demands,
        **asdict(result),
    }


def experiments():
    terms, high, low_p, high_p = baseline()
    ready = Shift(True, 16, 16, 12, 4)
    narrow = replace(ready, reviewers=12)
    jobs = {}

    def row(shift, p=low_p, retry=0, signal="common", weight=1, margin=4, fee=3):
        return (
            shift,
            margin,
            fee,
            dict(signal=signal, weight=weight, authority=Authority(p, 1), retry=retry),
        )

    legacy = replace(ready, free_code=False)
    jobs["baseline"] = simulate(replace(terms, fee=high), [row(legacy)])
    jobs["coding_only"] = simulate(replace(terms, fee=high), [row(ready)])
    jobs["pressure_only"] = simulate(terms, [row(legacy)])
    jobs["both"] = simulate(terms, [row(ready)])
    jobs["review_limit"] = simulate(terms, [row(narrow)])
    jobs["kit_limit"] = simulate(terms, [row(replace(ready, kits=12))])
    jobs["eligibility_limit"] = simulate(terms, [row(replace(ready, eligible=3))])
    jobs["retry"] = simulate(terms, [row(ready, retry=1)])
    for public in (False, True):
        tag = "revealed" if public else "hidden"
        jobs[tag] = simulate(
            terms,
            [
                row(narrow, p=p, weight=F(1, 2), signal=str(p) if public else "common")
                for p in (low_p, high_p)
            ],
        )
    # Equal marginal distributions of outside value and response in both pairings.
    for tag, first, second in [("opposed", F(1, 10), F(2, 5)), ("aligned", F(2, 5), F(1, 10))]:
        jobs[tag] = simulate(
            terms,
            [
                row(shift, p=p, weight=F(1, 2), margin=16, fee=0, retry=1)
                for shift, p in [(ready, first), (narrow, second)]
            ],
        )
    for name in (
        "refit",
        "twice_volunteers",
        "twice_trainers",
        "limited_input",
        "limited_input_more_trainers",
    ):
        jobs[name] = simulate(terms, [row(Factory(name, 90, 2000, 0, 4))])
    for tag, worker in [
        ("good_exit", Worker(100, 100, 60, 10, 10)),
        ("poor_exit", Worker(100, 100, 20, 10, 10)),
        ("cannot_wait", Worker(100, 100, 20, 0, 10)),
    ]:
        jobs[tag] = simulate(terms, [row(narrow)], worker=worker)
        jobs[tag + "_with_option"] = simulate(terms, [row(ready)], worker=worker)
    return jobs


def population(jobs, counts):
    """Disjoint, already solved disputes. No shared unallocated capacity."""
    if not counts or any(type(n) is not int or n < 1 for n in counts.values()):
        raise ValueError("Use positive integer counts of disputes")
    if len({jobs[k]["basis"]["days"] for k in counts}) != 1:
        raise ValueError("Use a common reporting horizon")
    paths = {
        path: sum(n * jobs[key]["paths"][path] for key, n in counts.items())
        for path in jobs[next(iter(counts))]["paths"]
    }
    return {
        "counts": counts,
        "disputes": sum(counts.values()),
        "expected_demands": sum(n * jobs[k]["demands"] for k, n in counts.items()),
        "expected_paths": paths,
    }


def cohorts(jobs):
    return {
        "reference": population(jobs, {"good_exit": 40, "poor_exit": 40, "cannot_wait": 20}),
        "less_exit": population(jobs, {"poor_exit": 80, "cannot_wait": 20}),
        "less_exit_and_funds": population(jobs, {"poor_exit": 20, "cannot_wait": 80}),
        "replacement": population(
            jobs,
            {
                "good_exit_with_option": 40,
                "poor_exit_with_option": 40,
                "cannot_wait_with_option": 20,
            },
        ),
    }


def custom(data):
    def amount(x):
        if type(x) not in (int, F, str):
            raise ValueError("Use integers, decimals or fraction strings")
        return F(x)

    if set(data) - {"worker"} != {"terms", "states"}:
        raise ValueError("Supply terms, states and optionally a worker")
    worker = (
        Worker(**{k: amount(v) for k, v in data["worker"].items()}) if "worker" in data else None
    )
    terms = Terms(**{k: amount(v) for k, v in data["terms"].items()})
    rows = []
    for r in data["states"]:
        (source,) = set(r).intersection({"shift", "factory"})
        if set(r) != {
            source,
            "margin",
            "activation",
            "signal",
            "weight",
            "approve",
            "execute_if_approved",
            "retry",
        }:
            raise ValueError("Each state must specify all physical and choice inputs")
        case = dict(
            signal=r["signal"],
            weight=amount(r["weight"]),
            retry=amount(r["retry"]),
            authority=Authority(amount(r["approve"]), amount(r["execute_if_approved"])),
        )
        scenario = Shift(**r[source]) if source == "shift" else Factory(**r[source])
        rows.append((scenario, amount(r["margin"]), amount(r["activation"]), case))
    return simulate(terms, rows, worker=worker)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--case", help="Print a named case including intermediate values")
    mode.add_argument("--scenario", type=Path, help="Read an alternative joint distribution")
    mode.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.scenario:
        data = json.loads(args.scenario.read_text(), parse_float=F)
        print(json.dumps(custom(data), default=_encode, indent=2))
        return
    jobs = experiments()
    book = {**jobs, "population": cohorts(jobs)}
    if args.case:
        if args.case not in book:
            p.error(f"Choose from {', '.join(book)}")
        print(json.dumps(book[args.case], default=_encode, indent=2))
        return
    encoded = json.dumps(book, default=_encode, indent=2)
    if args.print_json:
        print(encoded)
        return
    if json.loads(encoded) != json.loads(RESULT.read_text()):
        raise ValueError("One or more recorded comparisons changed")
    print(f"Verified {len(jobs)} disputes and four populations")


if __name__ == "__main__":
    main()
