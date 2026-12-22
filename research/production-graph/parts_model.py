"""Roll up documented counts and test component budgets for a fixed civilian design."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as F

from product_graph import records
from robot_demand import MILLION, PATHS, ledger, tonnes, wafers

KIT = "design:Berkeley Humanoid Lite"
BOARD = "board:B-G431B-ESC1"
MCU = "chip:STM32G431"
DRIVER = "chip:L6387ED"
SWITCH = "chip:STL180N6F7"
TRANSCEIVER = "chip:TCAN330DCNT"

# In thousandths of finished magnet mass, DOE table 2. No assertion about the kit's grade.
GRADES = {"M": (286, 14), "H": (272, 28), "SH": (258, 42)}
REFERENCE_T = 57_000  # IEA 2035 diversified-region NdFeB, tonnes of finished material.


def requirements(edges, root):
    """Count each path of a shared input. Exclude all unquantified links."""
    children = defaultdict(dict)
    for e in edges:
        if e.count is None:
            continue
        if (
            type(e.count) is not int
            or e.count < 1
            or e.kind not in {"configured_with", "specifies"}
        ):
            raise ValueError("Only positive integral requirements are supported")
        if e.end in children[e.start]:
            raise ValueError("Duplicate requirement")
        children[e.start][e.end] = e.count
    if root not in children:
        raise ValueError("No counted requirements for this root")
    totals = Counter()

    def expand(parent, units, ancestors):
        if parent in ancestors:
            raise ValueError("Cycle in fixed requirements")
        for child, quantity in children.get(parent, {}).items():
            count = quantity * units
            totals[child] += count
            expand(child, count, ancestors | {parent})

    expand(root, 1, set())
    return dict(sorted(totals.items()))


def capacity(need, budgets):
    """Independent quantity ceilings per period. Products cannot use substitutes here."""
    if not budgets or budgets.keys() - need.keys():
        raise ValueError("Supply at least one known counted component")
    for part, qty in budgets.items():
        if type(qty) is not int or qty < 0 or type(need[part]) is not int or need[part] < 1:
            raise ValueError("Invalid stock or requirement")
    limits = {part: qty // need[part] for part, qty in budgets.items()}
    n = min(limits.values())
    return {
        "units": n,
        "binding": sorted(k for k, v in limits.items() if v == n),
        "for_one_more": {
            part: max(0, (n + 1) * need[part] - q) for part, q in sorted(budgets.items())
        },
    }


def contents(kg, grade):
    if kg < 0:
        raise ValueError("Negative mass")
    light, heavy = GRADES[grade]
    if light + heavy != 300:
        raise ValueError("Composition must agree with DOE assumption")
    return {"nd_pr_t": tonnes(F(kg * light, 1000)), "dy_t": tonnes(F(kg * heavy, 1000))}


def year_check(millions, path):
    """Compare annual finished demand with the same year's reference. No stockpiling."""
    r = next(r for r in ledger(millions * MILLION, path, 8, F(5, 2)) if r.year == 2035)
    return {
        "builds": r.builds,
        "finished_t": tonnes(r.finished),
        "fraction_of_reference": round(float(r.finished / (1000 * REFERENCE_T)), 6),
        "content": {k: contents(r.finished, k) for k in GRADES},
    }


def examples():
    all_edges, _ = records(kit=True)
    base, _ = records()
    need = requirements(all_edges, KIT)
    example = {MCU: 2200, DRIVER: 6600, SWITCH: 13000}
    ratios = {f"{p}_{m}m": year_check(m, p) for p in PATHS for m in (10, 100, 1000)}
    return {
        "additional_edges": len(all_edges) - len(base),
        "requirements": need,
        "illustrative_component_limits": {
            "budget": example,
            "possible": capacity(need, example),
            "extra_switches": capacity(need, {**example, SWITCH: 13200}),
            "no_drivers": capacity(need, {**example, DRIVER: 0}),
        },
        "controller_starts_per_million_kits": {
            f"{area}_mm2": wafers(MILLION, need[MCU], area) for area in [4, 10, 20]
        },
        "hypothetical_full_size_fleets_2035": ratios,
        "max_builds_2035": {
            f"{pct}_percent": {
                str(float(mass)): int(F(REFERENCE_T * 1000 * pct, 100) // mass)
                for mass in [2, F(5, 2), 3]
            }
            for pct in (10, 25, 50, 100)
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--stock",
        action="append",
        default=[],
        metavar="COMPONENT=COUNT",
        help="Repeat for simultaneous component limits",
    )
    ap.add_argument("--root", default=KIT, help="Design or assembly node")
    args = ap.parse_args()
    try:
        need = requirements(records(kit=True)[0], args.root)
        stock = {}
        for raw in args.stock:
            name, value = raw.rsplit("=", 1)
            if name in stock:
                raise ValueError("Repeated budget for one part")
            stock[name] = int(value)
        out = capacity(need, stock) if stock else need
    except ValueError as exc:
        ap.error(str(exc))
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
