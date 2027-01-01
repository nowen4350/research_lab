"""Reconstruct the coupled repair example. Times are illustrative crew-hours."""

import argparse
import json
from fractions import Fraction as F
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "reserve-results.json"
SOURCES = HERE / "reserve-readings.json"
QUARTER = F(1, 4)
D = F(27, 256)
HOURS = 256


def shape(z):
    return z * (1 - z) * (1 - 2 * z)


def service(s, z):
    """Crew-hours for a full unit at a fixed partner state."""
    return HOURS * (2 - z + s * shape(z))


def optimum(s):
    if abs(s) > 1:
        raise ValueError("response outside family")
    return 768 - 27 * abs(s)


def serial_amount(h):
    return h**3 * (1 - h)


def turn_for_score(a):
    """Realize a score in [-1,1] with one deterministic switch."""
    if abs(a) > 1:
        raise ValueError("infeasible score")
    lo, hi = 0.0, 0.75
    for _ in range(55):
        mid = (lo + hi) / 2
        if serial_amount(mid) < float(abs(a) * D):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def plan(a):
    """Each stage gives a crew fraction assigned to X and a pair of end states."""
    h = turn_for_score(a)
    if a <= 0:
        return [(1, h, 0), (0, h, h), (0.5, 1, 1)]
    return [(0.5, 1 - h, 1 - h), (1, 1, 1 - h), (0, 1, 1)]


def inspection_plan(s, q):
    if not 0 <= q <= QUARTER:
        raise ValueError("inspection outside theorem")
    pre = [(1, q, 0), (0, q, q)]
    h = (3 - 2 * q) / 4
    if s >= 0:
        return pre + [(1, h, q), (0, h, h), (0.5, 1, 1)]
    return pre + [(0.5, QUARTER, QUARTER), (1, 1, QUARTER), (0, 1, 1)]


def gate_cost(q):
    """Worst regret in hours. The diagnostic at (q,q) is exact."""
    if not 0 <= q <= QUARTER:
        raise ValueError("inspection outside theorem")
    return 27 * (1 - (1 - 2 * q) ** 4) - HOURS * serial_amount(q)


def guaranteed(q, error):
    """A pre-work reading has additive error in crew-hours per full job."""
    if not 0 <= q <= 1 or error < 0:
        raise ValueError("invalid probe")
    strength = HOURS * abs(shape(q))
    if not strength or error >= strength:
        return F(27)
    return 27 * error / strength


def decision(q, error, reading):
    """Map the measured requirement to a normalized path score."""
    guaranteed(q, error)
    strength = HOURS * shape(q)
    if not strength or error >= abs(strength):
        return F(0)
    m = (reading - HOURS * (2 - q)) * (1 if strength > 0 else -1)
    if not error:
        return F(-1 if m > 0 else 1 if m < 0 else 0)
    return max(F(-1), min(F(1), -m / error))


def discrete(n, start, stop, s):
    """Shortest path in an integer lattice, one indivisible task per step.
    Each edge is computed directly from the rate at the other job.
    No path certificate enters this search. Return hours as a fraction.
    """
    if not 0 <= start <= stop <= n or n <= 0 or s not in (-1, 0, 1):
        raise ValueError("invalid grid")
    # Rate numerator over n^3 and a job increment of 1/n.
    edge = [(2 * n - j) * n * n + s * j * (n - j) * (n - 2 * j) for j in range(start, stop + 1)]
    row = [j * edge[0] for j in range(len(edge))]
    for i in range(1, len(edge)):
        row[0] = i * edge[0]
        for j in range(1, len(edge)):
            row[j] = min(row[j] + edge[j], row[j - 1] + edge[i])
    return F(HOURS * row[-1], n**4)


def discrete_gate(n):
    """Minimax over all routes to the quarter checkpoint, then optimal recourse.
    Each prefix has opposite deviations from its common baseline. At quarterly
    inspection the positive state binds even at its cheapest possible prefix.
    """
    if n < 8 or n % 8:
        raise ValueError("grid needs eighths")
    k = n // 4
    low = discrete(n, 0, k, 1)
    base = discrete(n, 0, k, 0)
    pos = low + discrete(n, k, n, 1) - 741
    neg = 2 * base - low + discrete(n, k, n, -1) - 741
    if neg > pos:
        raise ArithmeticError("candidate failed the matching lower bound")
    return pos


def witness_pair(q):
    """An adversarial pair with opposite tents on the unobserved half."""
    if not 0 <= q <= 1:
        raise ValueError("invalid probe")
    center = F(3, 4) if q <= F(1, 2) else QUARTER

    def tent(z):
        return F(3, 4) * max(F(0), QUARTER - abs(z - center))

    return center, tent


def report():
    lattice = []
    for n in [8, 16, 32, 64, 128, 256, 512]:
        a = discrete(n, 0, n, 1)
        b = discrete(n, 0, n, -1)
        if a != b or a < 741:
            raise ArithmeticError("discrete symmetry or bound failed")
        lattice.append(
            {"steps_per_job": n, "best_hours": str(a), "gate_regret_hours": str(discrete_gate(n))}
        )
    return {
        "units": "crew-hours, synthetic",
        "calibration": {
            "start": 512,
            "midpoint": 384,
            "end": 256,
            "quarter_low": 424,
            "quarter_high": 472,
        },
        "benchmarks": {"together": 768, "serial": 768, "best_extreme": 741, "wrong_extreme": 795},
        "probe": {
            "noise": 8,
            "midpoint_regret": 27,
            "quarter_regret": 9,
            "best_fraction": round((3 - sqrt(3)) / 6, 10),
            "best_regret": round(81 * sqrt(3) / 16, 10),
            "outside_family_lower_bound": 24,
        },
        "gate": [
            {
                "fraction": str(q),
                "contact_if_positive": str((3 - 2 * q) / 4),
                "worst_regret": str(gate_cost(q)),
                "negative_extreme_regret": str(HOURS * serial_amount(q)),
            }
            for q in [F(0), F(1, 32), F(1, 16), F(1, 8), F(3, 16), QUARTER]
        ],
        "grid": lattice,
    }


def integrate(s, stages, extension=1.04, max_step=float("inf")):
    """Solve the physical-time ODE independently until each work target is hit."""
    from scipy.integrate import solve_ivp

    x = y = elapsed = 0.0
    for u, a, b in stages:
        u, a, b = map(float, (u, a, b))
        if abs(x - a) + abs(y - b) < 1e-11:
            continue

        def segment(t, state, u=u):
            # Extension beyond the terminal event only keeps trial steps well-defined.
            left, right = state
            return [
                u / service(s, min(extension, right)),
                (1 - u) / service(s, min(extension, left)),
            ]

        def hit(t, state, u=u, a=a, b=b):
            return state[0] - a if u else state[1] - b

        hit.terminal = True
        hit.direction = 1
        sol = solve_ivp(
            segment,
            (0.0, 1200.0),
            [x, y],
            method="DOP853",
            events=hit,
            max_step=max_step,
            atol=1e-13,
            rtol=1e-12,
        )
        if sol.status != 1 or len(sol.t_events[0]) != 1:
            raise ArithmeticError("target not reached")
        x, y = sol.y[:, -1]
        if abs(x - a) + abs(y - b) > 1e-9:
            raise ArithmeticError("incorrect switching point")
        elapsed += float(sol.t[-1])
    if abs(x - 1) + abs(y - 1) > 1e-9:
        raise ArithmeticError("unfinished work")
    return elapsed


def comparison(extension, max_step):
    count = 0
    failed = 0
    maximum = 0.0
    for i in range(-8, 9):
        s = i / 8
        for j in range(-8, 9):
            a = j / 8
            observed = integrate(s, plan(a), extension, max_step)
            diff = abs(observed - (768 + 27 * s * a))
            failed += int(diff > 1e-6)
            maximum = max(maximum, diff)
            count += 1
        for q in [0.0, 1 / 32, 1 / 16, 1 / 8, 3 / 16, 1 / 4]:
            observed = integrate(s, inspection_plan(s, q), extension, max_step)
            regret = gate_cost(q) if s >= 0 else HOURS * serial_amount(q)
            diff = abs(observed - optimum(s) - abs(s) * regret)
            failed += int(diff > 1e-6)
            maximum = max(maximum, diff)
            count += 1
    if count != 391:
        raise ValueError("incomplete numerical check")
    return count, maximum, failed


def numerical():
    # The first setup is a recorded negative control. Preserve its discrepancy
    # without requiring future solver versions to repeat a particular miss.
    for name, extension, step in [
        ("clip at one", 1.0, float("inf")),
        ("extended", 1.04, float("inf")),
        ("short steps", 1.04, 6.0),
    ]:
        count, maximum, failed = comparison(extension, step)
        print(f"{name}, {count} ODE trials, max error {maximum:.6g} h, {failed} outside tolerance")
        if failed and name != "clip at one":
            raise ValueError("ODE discrepancy above 1e-6 h")


def sources(root):
    from data.evidence import anchors, archived

    docs = json.loads(SOURCES.read_text())["documents"]
    if set(docs) != {"recovery", "restoration", "regret"}:
        raise ValueError("source set changed")
    for name, doc in docs.items():
        anchors(archived(root, name, doc), doc)
    print(f"{len(docs)} sources, {sum(len(d['checks']) for d in docs.values())} text anchors")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--results", action="store_true")
    mode.add_argument("--sources", type=Path)
    args = parser.parse_args()
    out = report()
    if args.results:
        print(json.dumps(out, indent=2))
        return
    if json.loads(RESULTS.read_text()) != out:
        raise ValueError("stale reserve report")
    print("7 grids, 6 gate times, 2 opposite responses checked")
    if args.sources:
        sources(args.sources)
        numerical()


if __name__ == "__main__":
    main()
