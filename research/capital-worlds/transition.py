"""Dated investment model. Seek candidates with HiGHS, verify with rationals."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path

from data.evidence import read

HERE = Path(__file__).resolve().parent
OUT = HERE / "transition.json"
WITNESSES = HERE / "allocations.json"


# Index by location then good (FM, FH, UM, UH). Capacity is in pairs. A period
# has 1/10 the production time of the reference technology. Nothing in this
# file is fitted to a country.
@dataclass(frozen=True)
class Pathway:
    u: Q = Q(1)
    v: Q = Q(1)
    lag: int = 0
    stock: tuple = (1, 1, 2, 2)
    rounds: int = 6
    design: Q = Q(0)
    spread: bool = False
    power: tuple | None = None
    closed: bool = False
    age_in_transit: bool = False

    def __post_init__(self):
        if len(self.stock) != 4 or (self.power is not None and len(self.power) != 2):
            raise ValueError("Wrong number of capacity bounds")
        numbers = (self.u, self.v, self.design, *self.stock, *(self.power or ()))
        if any(not isinstance(v, (Q, int)) for v in numbers):
            raise ValueError("Use exact rates and supplies")
        if type(self.rounds) is not int or type(self.lag) is not int:
            raise ValueError("Discrete time required")
        if self.rounds <= 0 or self.lag < 0 or min(self.stock) <= 0:
            raise ValueError("Check period and stock")
        if not (0 <= self.u <= 1 and 0 <= self.v <= 1 and self.design >= 0):
            raise ValueError("Check delivery and design")
        if self.power is not None and min(self.power) < 0:
            raise ValueError("Negative external capacity")

    def rate(self, place, dest):
        base = (6, 3, 6, 3) if self.spread else (6, Q(3, 2), 2, 3)
        price = 1 / Q(base[place * 2 + dest % 2]) + self.design
        fraction = self.u if (place, dest) == (0, 2) else self.v if (place, dest) == (1, 1) else 1
        if self.age_in_transit and place != dest // 2:
            fraction *= Q(9, 10) ** self.lag
        return Q(fraction) / (price * 10)


def cases():
    lost = Q(1, 3)
    return {
        "isolated": Pathway(closed=True),
        "low_loss": Pathway(),
        "one_period_shipping": Pathway(lag=1),
        "two_period_shipping": Pathway(lag=2),
        "M_loss": Pathway(u=lost),
        "H_loss": Pathway(v=lost),
        "below_cut": Pathway(u=lost, v=lost),
        "below_cut_mismatch": Pathway(u=lost, v=lost, stock=(4, 1, 1, 4)),
        "mismatch_closed": Pathway(stock=(4, 1, 1, 4), closed=True),
        "surplus_host": Pathway(stock=(1, 1, 1, 4)),
        "equal": Pathway(stock=(1, 1, 1, 1)),
        "equal_slow": Pathway(stock=(1, 1, 1, 1), lag=2),
        "broad_cap": Pathway(power=(1, 2)),
        "F_cap": Pathway(power=(1, 10)),
        "U_cap": Pathway(power=(10, 2)),
        "paid_local": Pathway(design=Q(1, 4), closed=True),
        "paid_linked": Pathway(design=Q(1, 4)),
        "cheap_local": Pathway(design=Q(1, 4000), closed=True),
        "cheap_linked": Pathway(design=Q(1, 4000)),
        "spread_local": Pathway(spread=True, closed=True),
        "spread_linked": Pathway(spread=True),
        "paid_delay": Pathway(design=Q(1, 4), lag=1),
        "cheap_delay": Pathway(design=Q(1, 4000), lag=1),
        "spread_delay": Pathway(spread=True, lag=1),
        "paid_aged": Pathway(design=Q(1, 4), lag=1, age_in_transit=True),
        "aged_1": Pathway(lag=1, age_in_transit=True),
        "aged_2": Pathway(lag=2, age_in_transit=True),
    }


def dot(coef, vector):
    return sum((v * vector.get(i, 0) for i, v in coef.items()), Q(0))


def solve_tight(equations, columns):
    """Recover a vertex from candidate zero variables and tight inequalities.

    Substitute exact rationals throughout. Reject singular or inconsistent hints.
    """
    basis = {}
    for coeff, right in equations:
        lhs = {i: Q(v) for i, v in coeff.items() if i in columns and v}
        rhs = Q(right)
        while lhs:
            key = min(lhs)
            factor = lhs.pop(key)
            if key not in basis:
                basis[key] = ({i: v / factor for i, v in lhs.items()}, rhs / factor)
                break
            row, r = basis[key]
            rhs -= factor * r
            for j, c in row.items():
                lhs[j] = lhs.get(j, 0) - factor * c
                if not lhs[j]:
                    del lhs[j]
        else:
            if rhs:
                raise ValueError("Conflicting active constraints")
    if len(basis) != len(columns):
        raise ValueError("Underdetermined active set")
    vector = {}
    for i in sorted(basis, reverse=True):
        row, r = basis[i]
        vector[i] = r - dot(row, vector)
    return vector


def put(vec):
    return [[i, str(v)] for i, v in sorted(vec.items()) if v]


def take(encoded, size):
    if len({r[0] for r in encoded}) != len(encoded):
        raise ValueError("Repeated coordinate")
    if any(
        type(i) is not int or i < 0 or i >= size or not isinstance(v, str) or Q(v) <= 0
        for i, v in encoded
    ):
        raise ValueError("Bad coordinate")
    return {i: Q(v) for i, v in encoded}


class Program:
    """Maximize c.x subject to A.x <= b and x >= 0."""

    def __init__(self, names, rows, goal):
        self.names = names
        self.rows = rows
        self.goal = goal
        self.cols = [{} for _ in names]
        for j, (a, _) in enumerate(rows):
            for i, v in a.items():
                self.cols[i][j] = v

    def verify(self, pair):
        xs, ys = pair
        x = take(xs, len(self.names))
        y = take(ys, len(self.rows))
        if any(dot(row, x) > rhs for row, rhs in self.rows):
            raise ValueError("Infeasible physical plan")
        if any(dot(col, y) < self.goal.get(i, 0) for i, col in enumerate(self.cols)):
            raise ValueError("Insufficient upper bound")
        primal = dot(self.goal, x)
        dual = sum((self.rows[i][1] * v for i, v in y.items()), Q(0))
        if primal != dual:
            raise ValueError("Primal and dual differ")
        return primal

    def seek(self):
        import numpy as np
        from scipy.optimize import linprog

        a = np.zeros((len(self.rows), len(self.names)))
        for i, (row, _) in enumerate(self.rows):
            for j, coeff in row.items():
                a[i, j] = float(coeff)
        b = np.array([float(rhs) for _, rhs in self.rows])
        c = np.array([float(self.goal.get(i, 0)) for i in range(len(self.names))])
        # Tolerances find candidate supports only. No tolerance in verify().
        answer = linprog(
            -c,
            A_ub=a,
            b_ub=b,
            method="highs-ds",
            options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
        )
        if not answer.success:
            raise ValueError(answer.message)

        def selected(v):
            return set(np.flatnonzero(v > 1e-8).tolist())

        def tight(v):
            return np.flatnonzero(np.abs(v) < 1e-8).tolist()

        x = solve_tight([self.rows[i] for i in tight(answer.ineqlin.residual)], selected(answer.x))
        y = solve_tight(
            [(self.cols[i], self.goal.get(i, 0)) for i in tight(answer.lower.marginals)],
            selected(-answer.ineqlin.marginals),
        )
        pair = [put(x), put(y)]
        self.verify(pair)
        return pair


def program(
    spec,
    world=None,
    sign=1,
    *,
    floors=None,
    insured=False,
    honor=(Q(0), Q(0)),
    variable_floor=False,
):
    """Each place can devote attempts to either good for either destination.
    Shipments are new output only. Delivery to another country takes lag
    additional periods. Suspended stock cannot be used. Disposal is free.
    """
    names = []
    rows = []

    def var(*parts):
        names.append(parts)
        return len(names) - 1

    def cut(row, rhs=0):
        rows.append((row, Q(rhs)))

    deliveries = defaultdict(dict)
    inventory = {}
    for t in range(spec.rounds):
        for origin in range(2):
            attempted = {}
            for dest in range(4):
                abroad = origin != dest // 2
                arrive = t + 1 + (spec.lag if abroad else 0)
                rate = spec.rate(origin, dest)
                if arrive > spec.rounds or (abroad and spec.closed) or not rate:
                    continue
                i = var("produce", t, origin, dest)
                attempted[i] = 1
                deliveries[arrive, dest][i] = -rate
            for j in (2 * origin, 2 * origin + 1):
                if t:
                    cut(attempted | {inventory[t, j]: -1})
                else:
                    cut(attempted, spec.stock[j])
            if spec.power is not None:
                cut(attempted, spec.power[origin])
        for j in range(4):
            idx = var("stock", t + 1, j)
            inventory[t + 1, j] = idx
            row = deliveries[t + 1, j] | {idx: 1}
            if t:
                cut(row | {inventory[t, j]: Q(-9, 10)})
            else:
                cut(row, Q(9, 10) * spec.stock[j])
    fm = var("F")
    um = var("U")
    for h in range(4):
        cut({fm if h < 2 else um: 1, inventory[spec.rounds, h]: -1})
    if any(v < 0 or v > 1 or isinstance(v, float) for v in honor) or len(honor) != 2:
        raise ValueError("Invalid guarantee on inbound stock")
    if insured and floors is None:
        raise ValueError("Missing reference levels")
    fraction = None
    if variable_floor:
        if world is None or not insured:
            raise ValueError("Need full target and protected contingencies")
        fraction = var("retain")
        cut({fraction: 1}, 1)

    def floor(varid, level):
        if fraction is None:
            cut({varid: -1}, -level)
        else:
            cut({varid: -1, fraction: level})

    if floors is not None:
        for origin, k in enumerate((fm, um)):
            floor(k, floors[origin])
            if not insured:
                continue
            # If trade stops after period t, keep landed stocks and a
            # specified fraction of shipments already started. Duplicated
            # domestic suffixes are alternatives, never simultaneous resources.
            goods = (2 * origin, 2 * origin + 1)
            for t in range(1, spec.rounds):
                previous = {j: inventory[t, j] for j in goods}
                for later in range(t, spec.rounds):
                    use = {j: var("fallback", origin, t, later, j) for j in goods}
                    attempts = {i: 1 for i in use.values()}
                    if spec.power is not None:
                        cut(attempts, spec.power[origin])
                    for j in goods:
                        cut(attempts | {previous[j]: -1})
                        new = var("home", origin, t, later, j)
                        recourse = {new: 1, previous[j]: Q(-9, 10), use[j]: -spec.rate(origin, j)}
                        if honor[origin]:
                            for i, v in deliveries[later + 1, j].items():
                                _, when, source, _ = names[i]
                                if when < t and source != origin:
                                    recourse[i] = v * honor[origin]
                        cut(recourse)
                        previous[j] = new
                for j in goods:
                    floor(previous[j], floors[origin])
    if world is None:
        return Program(names, rows, {fm: 1, um: 1})
    cut({fm: -1, um: -1}, -world)
    return Program(names, rows, {fm: sign} if fraction is None else {fraction: 1})


def audit(paths, archive=None, renew=False):
    output = {}
    candidates = {}
    if not paths or (archive is not None and paths.keys() != archive.keys()):
        raise ValueError("Check schedule population")
    for name, spec in paths.items():
        if archive is not None and len(archive[name]) != 6:
            raise ValueError("Missing or surplus proof")
        cert = []

        def run(obj, cert=cert, name=name):
            if archive is None or renew:
                proof = obj.seek()
                if archive is not None and obj.verify(proof) != obj.verify(
                    archive[name][len(cert)]
                ):
                    raise ValueError("Objective changed")
            else:
                proof = archive[name][len(cert)]
            cert.append(proof)
            return obj.verify(proof)

        isolated = program(replace(spec, closed=True))
        alone = run(isolated)
        # With no exchange the feasible sets are independent. At maximal
        # joint output neither region can improve its isolated component.
        vector = take(cert[0][0], len(isolated.names))
        local = tuple(vector.get(isolated.names.index((label,)), Q(0)) for label in ("F", "U"))
        if sum(local) != alone:
            raise ValueError("Check reservation levels")
        full = run(program(spec))
        low = -run(program(spec, full, -1))
        high = run(program(spec, full, 1))
        if not 0 <= low <= high <= full:
            raise ValueError("Impossible distribution")
        protected = run(program(spec, floors=local))
        insured = run(program(spec, floors=local, insured=True))
        if not alone <= insured <= protected <= full:
            raise ValueError("Nested world optima disagree")
        candidates[name] = cert
        row = [full, low, high, *local, protected, insured]
        output[name] = {
            "exact": [str(x) for x in row],
            "display": [round(float(x), 7) for x in row],
        }
    return {
        "columns": [
            "world",
            "F minimum",
            "F maximum",
            "F local",
            "U local",
            "both guaranteed",
            "all exits guaranteed",
        ],
        "cases": output,
    }, candidates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group(required=True)
    opts.add_argument("--check", action="store_true")
    opts.add_argument("--refresh", action="store_true")
    opts.add_argument("--resolve", action="store_true")
    a = parser.parse_args()
    values, certs = audit(cases(), None if a.refresh else read(WITNESSES), a.resolve)
    if a.refresh:
        OUT.write_text(json.dumps(values, indent=2) + "\n")
        WITNESSES.write_text(json.dumps(certs, separators=(",", ":")) + "\n")
    elif values != read(OUT):
        raise ValueError("Recheck exact production bounds")
    print(f"{len(certs)} schedules and {sum(map(len, certs.values()))} exact optima")
