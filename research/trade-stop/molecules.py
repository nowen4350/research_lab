"""Physical manufacturing bills. Exact atom counts and grams, separately from proxies."""

import json
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).parent
# CIAAW abridged values, expressed as milligrams per mole.
MASS = {"C": 12011, "Al": 26982, "O": 15999, "F": 18998, "H": 1008}
REFRIGERANTS = {"R32": "CH2F2", "R125": "C2HF5", "R1234yf": "C3H2F4", "R290": "C3H8"}
BLENDS = {"R410A": {"R32": 500, "R125": 500}, "R454B": {"R32": 689, "R1234yf": 311}}
REACTIONS = {
    "calcination": ({"Al(OH)3": 2}, {"Al2O3": 1, "H2O": 3}),
    "electrolysis": ({"Al2O3": 2, "C": 3}, {"Al": 4, "CO2": 3}),
}
# UBA Table 21. Electronics is the parent of the PCB, wiring and capacitors.
BILLS = {
    "A": {
        "compressor": 6700,
        "steel": 12480,
        "aluminium": 3300,
        "copper": 6070,
        "PP": 7040,
        "PA6": 850,
        "electronics": 1340,
        "rubber": 4680,
    },
    "B": {
        "compressor": 13800,
        "steel": 7230,
        "aluminium": 3340,
        "copper": 6790,
        "PP": 7750,
        "PA6": 940,
        "electronics": 1480,
        "rubber": 5110,
    },
}
WEIGHTS = {"A": 42200, "B": 46500}
CHARGES = {"A": {"R32": 550, "R125": 550}, "B": {"R290": 550}}
UTILITIES = {
    "A": {"Wh": 35700, "diesel_kJ": 45300, "water_ml": 4600},
    "B": {"Wh": 40100, "diesel_kJ": 51000, "water_ml": 5200},
}


def atoms(formula):
    """Small grammar for neutral formulas in this study, with grouping."""
    tokens = re.findall(r"[A-Z][a-z]?|[1-9][0-9]*|[()]", formula)
    if not tokens or "".join(tokens) != formula:
        raise ValueError(formula)
    stack = [Counter()]
    i = 0
    while i < len(tokens):
        term = tokens[i]
        i += 1
        if term == "(":
            stack.append(Counter())
            continue
        if term == ")" and len(stack) > 1 and stack[-1]:
            group = stack.pop()
        elif term in MASS:
            group = {term: 1}
        else:
            raise ValueError(formula)
        n = 1
        if i < len(tokens) and tokens[i].isdigit():
            n = int(tokens[i])
            i += 1
        stack[-1].update({k: v * n for k, v in group.items()})
    if len(stack) != 1:
        raise ValueError(formula)
    return stack[0]


def mass(formula):
    return sum(MASS[k] * n for k, n in atoms(formula).items())


def tally(side):
    out = Counter()
    for formula, coefficient in side.items():
        if type(coefficient) is not int or coefficient <= 0:
            raise ValueError("Positive integer coefficients required")
        out.update({k: n * coefficient for k, n in atoms(formula).items()})
    return out


def equation(left, right):
    a, b = tally(left), tally(right)
    if not a or a != b:
        raise ValueError("Unbalanced equation")
    return {
        "left": left,
        "right": right,
        "atoms": dict(a),
        "mg_per_as_written": sum(MASS[k] * v for k, v in a.items()),
    }


def blend(parts):
    if sum(parts.values()) != 1000 or min(parts.values()) <= 0:
        raise ValueError("Use positive parts per thousand by mass")
    amount = {k: F(w * 1000, mass(REFRIGERANTS[k])) for k, w in parts.items()}
    fluorine = sum(amount[k] * atoms(REFRIGERANTS[k])["F"] * MASS["F"] for k in parts)
    return {
        "grams_per_kg": parts,
        "mol_pct": {k: round(float(100 * n / sum(amount.values())), 5) for k, n in amount.items()},
        "fluorine_g_per_kg": round(float(fluorine / 1000), 4),
    }


def upstream(tonnes, primary=100, retention=100):
    """Primary metal needed for the identified aluminium line only."""
    if not (0 <= primary <= 100 and 0 < retention <= 100 and tonnes >= 0):
        raise ValueError("Invalid mass fraction")
    al = F(tonnes) * F(primary, retention)
    molar = mass("Al")
    rows = {
        "primary_al_t": al,
        "alumina_t": al * mass("Al2O3") / (2 * molar),
        "hydroxide_t": al * mass("Al(OH)3") / molar,
        "water_t": al * 3 * mass("H2O") / (2 * molar),
        "carbon_t": al * 3 * mass("C") / (4 * molar),
        "reaction_co2_t": al * 3 * mass("CO2") / (4 * molar),
        "smelter_MWh_at_2015_intensity": al * F(14829, 1000),
    }
    if (
        rows["hydroxide_t"] != rows["alumina_t"] + rows["water_t"]
        or rows["alumina_t"] + rows["carbon_t"] != al + rows["reaction_co2_t"]
    ):
        raise ArithmeticError("Mass failed to balance")
    return {k: round(float(x), 4) for k, x in rows.items()}


def factory(name, n):
    b = BILLS[name]
    tonnes = {k: F(v * n, 10**6) for k, v in b.items()}
    liquids = {k: F(v * n, 10**6) for k, v in CHARGES[name].items()}
    if n <= 0 or type(n) is not int:
        raise ValueError("Use integer appliances")
    return {
        "appliances": n,
        "bill_t": {k: float(v) for k, v in tonnes.items()},
        "bill_minus_reported_g": sum(b.values()) - WEIGHTS[name],
        "initial_t": {k: float(v) for k, v in liquids.items()},
        "factory_inputs": {k: v * n for k, v in UTILITIES[name].items()},
        "aluminium_all_primary": upstream(tonnes["aluminium"]),
        "aluminium_half_primary_90pct_retention": upstream(tonnes["aluminium"], 50, 90),
    }


def choices(n, caps, a, b):
    """Feasible n-unit mixes. x is the number of A units, n-x the number of B."""
    if type(n) is not int or n < 0 or not caps:
        raise ValueError("Invalid target")
    low, high = 0, n
    for key, amount in caps.items():
        if any(type(z) is not int or z < 0 for z in (a[key], b[key], amount)):
            raise ValueError("Unit counts must be nonnegative integers")
        slope = a[key] - b[key]
        rhs = amount - b[key] * n
        if slope > 0:
            high = min(high, rhs // slope)
        elif slope < 0:
            low = max(low, -((-rhs) // slope))
        elif rhs < 0:
            return None
    return [low, high] if low <= high else None


def ceiling(caps, a, b):
    """Greatest feasible units by monotone search. Need a finite upper bound."""
    if not all(any(x[k] > 0 for k in caps) for x in (a, b)):
        raise ValueError("No finite bound")
    low = 0
    high = 1 + sum(min(caps[k] // v[k] for k in caps if v[k] > 0) for v in (a, b))
    while high - low > 1:
        mid = (low + high) // 2
        if choices(mid, caps, a, b):
            low = mid
        else:
            high = mid
    return {"units": low, "a_interval": choices(low, caps, a, b)}


def wire_debit(a, b, limits):
    # The wiring is a child of electronics. The bill mass stays fixed.
    # Change which purchases use this budget, including fractions of wiring.
    wire = (940, 1030)
    rows = {}
    for share in (0, 10, 50, 100):
        x, y = [
            v | {"copper": v["copper"] + k * share // 100}
            for k, v in zip(wire, (a, b), strict=True)
        ]
        rows[str(share)] = ceiling(limits, x, y)
    return {"wiring_g": list(wire), "share_pct": rows}


def mix():
    # Purely illustrative caps on additional orders. All other resources are slack.
    a, b = BILLS.values()
    limits = {"copper": 6_400_000_000, "steel": 10_000_000_000}
    order = 1_000_000
    single = {k: choices(order, {k: v}, a, b) for k, v in limits.items()}
    extra = {}
    for key, other in [("steel", "copper"), ("copper", "steel")]:
        u, v = single[other]
        extra[key] = min(x * a[key] + (order - x) * b[key] for x in (u, v)) - limits[key]
    return {
        "limit_g": limits,
        "new_order": order,
        "a_univariate": single,
        "joint": ceiling(limits, a, b),
        "same_copper_budget": wire_debit(a, b, limits),
        "one_input_relief_g": extra,
        "change_both_limits_basis_points": {
            str(delta): ceiling({k: v * (10000 + delta) // 10000 for k, v in limits.items()}, a, b)[
                "units"
            ]
            for delta in (-500, -20, 0, 20, 500)
        },
    }


def run():
    return {
        "equations": {k: equation(*v) for k, v in REACTIONS.items()},
        "formulas": {
            k: {"formula": v, "atoms": dict(atoms(v)), "mg_per_mol": mass(v)}
            for k, v in REFRIGERANTS.items()
        },
        "blends": {k: blend(v) for k, v in BLENDS.items()},
        "factories": {
            model: {str(n): factory(model, n) for n in (1000000, 2000000)} for model in BILLS
        },
        "mix": mix(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
