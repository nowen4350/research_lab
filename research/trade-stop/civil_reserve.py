"""What can a shared equipment program take after civilian orders are protected?

All quantities are fixed-price fractions of one year's FIGARO orders. No
military production coefficient or criticality weight is inferred here.
"""

import argparse
import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from certificates import exact_grid
from compatibility import acceptance
from figaro import read
from market_allocation import shares
from scipy import sparse
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
RESULT = HERE / "civil-reserve.json"
CORE = ["A01", "C10-12", "C19", "C21", "D35", "E36", "E37-39", "H49", "H52", "J61", "Q86", "Q87_88"]
GEAR = ["C26", "C27", "C28", "C29", "C30"]
PPM = 10**6


@dataclass(frozen=True)
class Policy:
    civil: float = 0.90
    capital: float = 0.90
    partner: float = 0.50
    access: float = 1.0
    residual: float = 0.0
    mode: str = "world"
    accept: float = 0.0
    pooled: bool = False
    protect_rest: bool = False
    weighted: bool = False

    def __post_init__(self):
        if self.weighted and not self.protect_rest:
            raise ValueError("Only residual orders have a flexible comparison")
        fractions = (
            self.civil,
            self.capital,
            self.partner,
            self.access,
            self.residual,
            self.accept,
        )
        if not all(0 <= v <= 1 for v in fractions) or self.mode not in {"base", "direct", "world"}:
            raise ValueError("Invalid policy")


def orders(net):
    if not set(CORE + GEAR).issubset(net.sectors):
        raise ValueError("Missing service or equipment industries")
    final = net.final.sum(axis=0).transpose(1, 0, 2)
    core = final[:, :, :3].sum(axis=2) * np.isin(net.sectors, CORE)
    gear = final[:, :, 3] * np.isin(net.sectors, GEAR)
    other = np.maximum(net.demand - core - gear, 0)
    np.testing.assert_allclose(core + gear + other, net.demand, atol=1e-7, rtol=1e-10)
    return core, gear, other


def routes(net, policy):
    us, cn = (net.areas.index(k) for k in ("US", "CN"))
    keep = np.ones_like(net.trade)
    if policy.mode == "world":
        keep[cn] = 0
    elif policy.mode == "direct":
        keep[cn, :, us] = 0
    # Home production stays in the producing area until it is exported.
    for i in range(net.c):
        keep[i, :, i] = 1
    cap = net.output.copy()
    if policy.accept:
        cap[us] *= acceptance(net, keep, "US", floor=policy.accept, extra=0.10)
    if not policy.pooled:
        keep[:, :, us] *= policy.access
    for i in range(net.c):
        keep[i, :, i] = 0
    # No foreign buyer has to keep supplying China after China stops exporting.
    if policy.mode == "world":
        keep[:, :, cn] = 0
    return net.trade * keep, cap


def stress(net, policy):
    us, cn = (net.areas.index(k) for k in ("US", "CN"))
    core, gear, other = orders(net)
    protected = policy.partner * (core + gear)
    protected[cn] = 0
    protected[us] = (
        policy.civil * core[us] + policy.capital * gear[us] + policy.residual * other[us]
    )
    target = np.zeros_like(gear)
    target[us] = gear[us]
    if policy.protect_rest:
        if policy.residual:
            raise ValueError("Resolve other uses only once")
        protected[us] += 0.50 * gear[us]
        target[us] = other[us]
    if min(gear[us, net.sectors.index(k)] for k in GEAR) <= 0:
        raise ValueError("Empty investment class")
    return protected, target


def optimize(upper, matrix, supplier, limit, floor, goal, budget=None, *, weighted=False):
    """Use the objective's own units. Bound the solution with nonnegative dual prices."""
    n = len(upper)
    unit = sparse.eye(n, format="csr")
    shipments, incoming = supplier
    # Either one common fraction, or a separate delivery per positive residual class.
    positions = np.flatnonzero(goal > 0)
    scale = goal.sum()
    if scale <= 0:
        raise ValueError("Empty basket")
    if weighted:
        served = sparse.eye(n, format="csr")[:, positions]
        caps = goal[positions]
    else:
        served = sparse.csr_matrix(goal[:, None])
        caps = [10.0]
    a = sparse.bmat(
        [
            [-unit, shipments, None],
            [matrix - unit, shipments - incoming, served],
        ],
        format="csr",
    )
    b = np.r_[np.zeros(n), -floor]
    bounds = np.r_[upper, limit, caps]
    if budget is not None:
        selected, share = budget
        a = sparse.vstack(
            [a, sparse.csr_matrix(np.r_[np.zeros(n), selected, np.zeros(len(caps))])], format="csr"
        )
        b = np.r_[b, limit[selected].sum() * share]
    c = np.zeros_like(bounds)
    c[-len(caps) :] = 1 if weighted else scale
    fit = linprog(
        -c,
        A_ub=a,
        b_ub=b,
        bounds=np.column_stack((np.zeros_like(bounds), bounds)),
        method="highs-ds",
        options={"primal_feasibility_tolerance": 1e-8, "dual_feasibility_tolerance": 1e-9},
    )
    if fit.status == 2:
        return None
    if not fit.success:
        raise ArithmeticError(fit.message)
    x = fit.x
    y = np.maximum(-fit.ineqlin.marginals, 0)
    price_bound = b @ y + bounds @ np.maximum(c - a.T @ y, 0)
    error = max(
        abs(price_bound - c @ x) / scale,
        float(np.max(a @ x - b)),
        float(np.max(x - bounds)),
        float(-x.min()),
    )
    if not np.isfinite(error) or error > 1e-5 or (not weighted and x[-1] >= 9.999):
        raise ArithmeticError("Check LP or bounds")
    return x[: -len(caps)], y[n : 2 * n], served @ x[-len(caps) :], float(c @ x / scale)


def world(net, p):
    """A shipment must be covered by its source's output and can serve only one user."""
    allowed, cap = routes(net, p)
    protected, target = stress(net, p)
    origins, items, dests = np.nonzero(allowed > 0)
    n = net.n
    m = len(items)
    ones = np.ones(m)
    columns = np.arange(m)

    def incidence(k):
        return sparse.csr_matrix((ones, (net.s * k + items, columns)), (n, m))

    out = incidence(origins)
    inc = incidence(dests)
    ratios = shares(net)
    mat = sparse.block_diag([sparse.csr_matrix(a) for a in ratios], format="csr")
    fit = optimize(
        cap.ravel(),
        mat,
        (out, inc),
        allowed[origins, items, dests],
        protected.ravel(),
        target.ravel(),
        (dests == net.areas.index("US"), p.access) if p.pooled else None,
        weighted=p.weighted,
    )
    if fit is None:
        return None
    x, _, orders_met, level = fit
    # Reconstruct all delivery accounts independently of the sparse LP indexing.
    flows = np.zeros_like(allowed)
    flows[origins, items, dests] = x[n:]
    if p.pooled:
        us = net.areas.index("US")
        if flows[:, :, us].sum() > p.access * allowed[:, :, us].sum() + 1e-5:
            raise ArithmeticError("Joint import budget exceeded")
    production = x[:n].reshape(cap.shape)
    sent = flows.sum(axis=2)
    used = (
        np.einsum("aij,aj->ai", ratios, production) + protected + orders_met.reshape(target.shape)
    )
    if (
        np.max(sent - production) > 1e-5
        or np.max(used - production + sent - flows.sum(axis=0).T) > 1e-5
        or np.any(flows > allowed + 1e-5)
        or np.min(flows) < -1e-5
    ):
        raise ArithmeticError("Shipment ledger failed")
    return level


def local(net, p):
    """Forgive exports and give the US every permitted route, ignoring any pooled budget."""
    i = net.areas.index("US")
    allowed, cap = routes(net, p)
    protected, target = stress(net, p)
    matrix = shares(net)[i]
    incoming = allowed[:, :, i].sum(axis=0)
    empty = sparse.csr_matrix((net.s, 0))
    fit = optimize(
        cap[i], matrix, (empty, empty), [], protected[i] - incoming, target[i], weighted=p.weighted
    )
    if fit is None:
        return None
    _, y, _, level = fit
    return level, y


def certificate(net):
    """An exact necessary cut, with prices proposed by the domestic relaxation."""
    area = net.areas.index("US")
    p = Policy(access=0.25)
    _, prices = local(net, p)
    core, gear, _ = orders(net)
    inputs = exact_grid(net.use[area]).tolist()
    cap = exact_grid(net.output[area]).tolist()
    external = routes(net, Policy())[0][:, :, area].sum(axis=0)
    # Exact decimal coefficients in units of EUR 1,000, never a point price forecast.
    w = [round(float(t) * 10**9) for t in prices]
    if min(w) < 0:
        raise ValueError("Negative certificate price")

    def weighted(b):
        return sum(x * y for x, y in zip(w, b, strict=True))

    gains = [
        max(0, cap[j] * w[j] - weighted(col)) for j, col in enumerate(zip(*inputs, strict=True))
    ]
    totals = [weighted(exact_grid(v).tolist()) for v in (core[area], gear[area], external)]
    return {"weights": w, "sums": totals + [sum(gains)]}


def care(net):
    """Optimistic necessary condition on one assumed fixed input, even before other users."""
    us, cn = (net.areas.index(k) for k in ("US", "CN"))
    good, buyer = (net.sectors.index(k) for k in ("C13-15", "Q87_88"))
    core, _, _ = orders(net)
    imports = routes(net, Policy())[0][:, buyer, us].sum()
    masses = [
        net.output[us, buyer],
        net.use[us, good, buyer],
        net.z[cn, good, us, buyer],
        net.use[us, buyer, buyer],
        core[us, buyer],
        imports,
    ]
    output, textile, lost, own, final, foreign = exact_grid(np.array(masses)).tolist()
    if not 0 < lost < textile or not 0 <= own < output or final <= 0:
        raise ValueError("Check consumption and input coverage")
    # y*(output-own)+foreign >= .9*final and y*textile <= k*(textile-lost).
    required = (9 * final - 10 * foreign) * textile
    allowed = 10 * (output - own) * (textile - lost)
    return {
        "output": output,
        "textile": textile,
        "from_china": lost,
        "own": own,
        "consumption": final,
        "imports": foreign,
        "min_extra_ppm": round(PPM * (required / allowed - 1)),
        "coverage_cap_ppm": round(
            PPM
            * (11 * (textile - lost) * (output - own) + 10 * foreign * textile)
            / (10 * final * textile)
        ),
    }


def cases():
    ref = Policy()
    return {
        "unprotected": replace(ref, civil=0, capital=0),
        "services_only": replace(ref, capital=0),
        "half_gear": replace(ref, capital=0.50),
        "protected": ref,
        "full": replace(ref, civil=1, capital=1),
        "residual_half": replace(ref, residual=0.5),
        "direct": replace(ref, mode="direct"),
        "open": replace(ref, mode="base"),
        "quarter": replace(ref, access=0.25),
        "pooled_quarter": replace(ref, access=0.25, pooled=True),
        "quarter_residual": replace(ref, access=0.25, residual=0.5),
        "pooled_residual": replace(ref, access=0.25, pooled=True, residual=0.5),
        "rest_at_26": replace(ref, access=0.26, protect_rest=True),
        "rest_at_half": replace(ref, access=0.5, protect_rest=True),
        "rest_at_full": replace(ref, protect_rest=True),
        "rest_pooled": replace(ref, access=0.25, pooled=True, protect_rest=True),
        "total_at_26": replace(ref, access=0.26, protect_rest=True, weighted=True),
        "total_at_half": replace(ref, access=0.5, protect_rest=True, weighted=True),
        "total_at_full": replace(ref, protect_rest=True, weighted=True),
        "total_pooled": replace(ref, access=0.25, pooled=True, protect_rest=True, weighted=True),
        "next": replace(ref, access=0.26),
        "half": replace(ref, access=0.5),
        "no_imports": replace(ref, access=0),
        "loose_acceptance": replace(ref, accept=0.01),
        "strict_acceptance": replace(ref, accept=0.001),
        "higher_partner": replace(ref, partner=0.8),
        "partners_only": replace(ref, civil=0, capital=0, partner=0.80),
        "lower_partner": replace(ref, partner=0),
    }


def column(net, p):
    hi = local(net, p)
    level = world(net, p)
    if level is not None and (hi is None or level > hi[0] + 1e-6):
        raise ArithmeticError("Relaxation violated")
    return {
        "joint": None if level is None else round(level * PPM),
        "us_ceiling": None if hi is None else round(hi[0] * PPM),
    }


def build(source):
    out = {}
    for year, net in read(source, [2022, 2023, 2024]):
        if net.audit()["balance_error_max_million"] != 0:
            raise ValueError("Unbalanced source")
        report = {}
        for name, p in cases().items():
            if year != 2024 and name not in {"protected", "quarter", "next"}:
                continue
            report[name] = column(net, p)
            print(year, name, report[name], flush=True)
        out[str(year)] = report
        if year == 2024:
            out["cut"] = certificate(net)
            out["care"] = care(net)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    rebuilt = build(args.path)
    if args.save:
        with args.save.open("x") as f:
            f.write(json.dumps(rebuilt, indent=2) + "\n")
    elif rebuilt != json.loads(RESULT.read_text()):
        raise ValueError("Changed reserve calculation")
