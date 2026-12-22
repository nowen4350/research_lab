"""Annual cohorts, separate material ledgers and a fixed-capacity feasibility check."""

import argparse
import json
import math
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product

FIRST = 2027
YEARS = 14
MILLION = 10**6
PATHS = {"linear": 1, "backloaded": 2}


def cohorts(target, path, life, horizon=YEARS):
    """Annual additions include replacements, starting with no installed units."""
    ages = (life,) if isinstance(life, int) else tuple(life)
    if not ages or min(*ages, horizon) < 1 or target < 0 or path not in PATHS:
        raise ValueError(
            "Positive lifetime and horizon, nonnegative target and known path required"
        )
    exponent = PATHS[path]
    builds = []
    previous = 0
    for t in range(horizon):
        stock = target * (t + 1) ** exponent // horizon**exponent
        # Reassign each replacement cohort to the same lifetime distribution.
        due = sum(builds[t - a] for a in ages if t >= a)
        retiring = due if len(ages) == 1 else F(due, len(ages))
        added = stock - previous + retiring
        builds.append(added)
        yield stock, added, retiring
        previous = stock


@dataclass(frozen=True)
class Flow:
    year: int
    robots: int
    builds: int | F
    retires: int | F
    installed: F
    finished: F
    feed: F
    returned: F
    outside: F
    bank: F
    loss: F


def ledger(
    target,
    path,
    life,
    kg,
    *,
    yield_rate=F(9, 10),
    return_rate=F(1, 2),
    scrap_rate=F(4, 5),
    horizon=YEARS,
):
    """Mass in kg. Recovery arrives at year end. No external scrap is silently credited."""
    if not (0 < yield_rate <= 1 and 0 <= return_rate <= 1 and 0 <= scrap_rate <= 1 and kg > 0):
        raise ValueError("Invalid mass, yield or recovery rate")
    if any(type(n) not in (int, F) for n in (kg, yield_rate, return_rate, scrap_rate)):
        raise TypeError("Supply exact numbers")
    bank = held = F(0)
    for year, (stock, builds, retires) in enumerate(cohorts(target, path, life, horizon), FIRST):
        finished = F(kg) * builds
        feed = finished / yield_rate
        scrap = feed - finished
        recovered = return_rate * retires * kg + scrap_rate * scrap
        outside = max(F(0), feed - bank)
        bank += outside - feed + recovered
        lost = scrap + retires * kg - recovered
        installed = kg * stock
        if outside - lost != installed + bank - held or min(bank, lost, outside) < 0:
            raise ValueError("Material balance failed")
        held = installed + bank
        yield Flow(
            year, stock, builds, retires, installed, finished, feed, recovered, outside, bank, lost
        )


def needed(rows):
    """Smallest constant annual outside allowance with perfect anticipation and storage."""
    total = F(0)
    for t, row in enumerate(rows, 1):
        yield (total + row.feed) / t
        total += row.feed - row.returned


def feasible(rows, cap):
    """Each delivery can precede its use, but this year's recovery cannot."""
    stock = 0
    for row in rows:
        stock += cap
        if stock < row.feed:
            return False
        stock += row.returned - row.feed
    return True


def tonnes(kg):
    return round(float(kg / 1000), 3)


def metrics(rows):
    total = sum(r.outside for r in rows)
    cap = max(needed(rows))
    if not feasible(rows, cap) or (cap > 0 and feasible(rows, cap - F(1, 1000))):
        raise ValueError("Outside allowance does not bind")
    peak = max(rows, key=lambda r: r.outside)
    return {
        "built": round(sum(r.builds for r in rows)),
        "retired": round(sum(r.retires for r in rows)),
        "peak_units": round(max(r.builds for r in rows)),
        "installed_t": tonnes(rows[-1].installed),
        "cumulative_outside_t": tonnes(total),
        "last_bank_t": tonnes(rows[-1].bank),
        "cumulative_loss_t": tonnes(sum(r.loss for r in rows)),
        "peak_finished_t": tonnes(max(r.finished for r in rows)),
        "peak_feed_t": tonnes(max(r.feed for r in rows)),
        "peak_outside_t": tonnes(peak.outside),
        "first_peak_year": peak.year,
        "constant_cap_t": tonnes(cap),
    }


def wafers(builds, positions, die_area, *, diameter=200, packing=F(4, 5), yield_rate=F(9, 10)):
    """Area equivalents at a single illustrative process. Excludes packaging."""
    if not (
        builds >= 0
        and min(positions, die_area, diameter) > 0
        and 0 < packing <= 1
        and 0 < yield_rate <= 1
    ):
        raise ValueError("Invalid wafer inputs")
    gross_dies = math.floor(math.pi * (diameter / 2) ** 2 * packing / die_area)
    if not gross_dies:
        raise ValueError("Die too large for assumed packing")
    return math.ceil(F(builds * positions, gross_dies) / yield_rate)


def expansion(rows, baseline, lag):
    """Minimum extra annual allowance after a fixed build lag, or None if too late."""
    if baseline < 0 or lag < 0:
        raise ValueError("Negative baseline or lag")
    increment = F(0)
    for t, annual in enumerate(needed(rows), 1):
        gap = (annual - baseline) * t
        if gap > 0:
            if t <= lag:
                return None
            increment = max(increment, gap / (t - lag))
    return increment


def scenarios():
    central = {}
    for path, target_m in product(PATHS, [10, 100, 1000]):
        name = f"{path}_{target_m}m"
        central[name] = {
            item: metrics(list(ledger(target_m * MILLION, path, 8, kg)))
            for item, kg in (("copper", 6), ("ndfeb", F(5, 2)))
        }
    stress = {}
    for path in PATHS:
        by_mode = {}
        for tag, rate in [("no_returns", 0), ("central", F(1, 2)), ("high", F(9, 10))]:
            for label, life in [("5", 5), ("8", 8), ("12", 12), ("mixed", (5, 8, 8, 11))]:
                rows = list(
                    ledger(
                        1000 * MILLION,
                        path,
                        life,
                        F(5, 2),
                        return_rate=rate,
                        scrap_rate=F(4, 5) if rate else 0,
                    )
                )
                metrics_for_path = metrics(rows)
                by_mode[f"{tag}_{label}"] = {
                    k: metrics_for_path[k]
                    for k in ("built", "peak_units", "peak_outside_t", "constant_cap_t")
                }
        stress[path] = by_mode
    timing = {}
    for path, lag in product(PATHS, (0, 4, 8)):
        rows = ledger(1000 * MILLION, path, 8, F(5, 2))
        delta = expansion(rows, 150 * MILLION, lag)
        timing[f"{path}_{lag}"] = None if delta is None else tonnes(delta)
    silicon = {
        f"{path}_{count}x{area}": wafers(
            central[f"{path}_1000m"]["ndfeb"]["peak_units"], count, area
        )
        for path, count, area in product(PATHS, (4, 23), (4, 10, 20))
    }
    return {
        "extra_t_after_lag": timing,
        "central": central,
        "ndfeb_sensitivity": stress,
        "peak_wafer_starts": silicon,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--millions", default=100, type=int)
    ap.add_argument("--path", choices=PATHS, default="linear")
    ap.add_argument(
        "--ages",
        type=int,
        nargs="+",
        default=[8],
        help="Equally weighted lifetimes, repeated ages count again",
    )
    ap.add_argument("--kg", type=F, default=F(5, 2), help="Finished mass per robot")
    ap.add_argument("--yield-rate", type=F, default=F(9, 10))
    ap.add_argument("--return-rate", type=F, default=F(1, 2))
    ap.add_argument("--scrap-rate", type=F, default=F(4, 5))
    ap.add_argument("--annual", action="store_true")
    args = ap.parse_args()
    rows = list(
        ledger(
            args.millions * MILLION,
            args.path,
            args.ages,
            args.kg,
            yield_rate=args.yield_rate,
            return_rate=args.return_rate,
            scrap_rate=args.scrap_rate,
        )
    )
    data = metrics(rows)
    if args.annual:
        data["annual"] = [
            dict(
                year=r.year,
                stock=r.robots,
                built=round(r.builds),
                retired=round(r.retires),
                outside_t=tonnes(r.outside),
                recovered_t=tonnes(r.returned),
                bank_t=tonnes(r.bank),
            )
            for r in rows
        ]
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
