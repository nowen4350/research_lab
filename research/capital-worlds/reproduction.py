"""Changing the reproducibility of capital. Rates are hypothetical experiments."""

import argparse
import hashlib
import json
import logging
from fractions import Fraction as Q
from math import sqrt
from pathlib import Path

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "reproduction-evidence.json"
TARGET = HERE / "reproduction.json"


def verify_sources(root):
    records = read(LEDGER)["documents"]
    passages = 0
    for name, info in records.items():
        path = root / "reproduction" / "work" / name
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != info["sha256"]:
                raise ValueError("Source changed: " + name)
        anchors(path, info, compact=True)
        passages += len(info["checks"])
    if not passages:
        raise ValueError("Missing anchors")
    print(f"{len(records)} references, {passages} passages matched")


def harmonic(costs):
    """Rates of inputs, expressed in common attempts per unit of each good."""
    if not costs or min(costs) < 0 or sum(costs) <= 0:
        raise ValueError("Need a positive total requirement")
    return Q(1) / sum(costs)


def rate(product):
    if not 0 <= product <= 1:
        raise ValueError("Retention must be in the unit interval")
    return (
        1.2 if 6 * product <= 1 else 12 * product / (3 * product + sqrt(product**2 + 8 * product))
    )


def trade(u, v):
    g = rate(u * v)
    if 6 * u * v <= 1:
        return {"rate": g, "physical_U_to_F": None, "weight_U": None, "value_U_to_F": None}
    units = u * (6 - g) / g
    r = g / (2 * u * (3 - g))
    return {
        k: round(x, 9)
        for k, x in {
            "rate": g,
            "physical_U_to_F": units,
            "weight_U": r,
            "value_U_to_F": r * units,
        }.items()
    }


def best(s, g, d):
    """Take services now or build. The continuation weight includes the terminal stock."""
    if not 0 <= s <= 1 or g <= 0 or not 0 < d < 1:
        raise ValueError("Check survival, technology and discount")
    f = min(Q(1), (1 - d) * (s + g) / g)
    return f, s + g - g * f


def stock(p, n, acceleration=Q(1)):
    """A paid service bill per new unit. No charge for existing copies."""
    if n < 0 or p < 0 or acceleration < 1:
        raise ValueError("Check service schedule")
    k = Q(1)
    for t in range(n):
        k += k if p == 0 else min(k, acceleration**t / p)
    return k


def cutoff(d, lag, decay=Q(1)):
    """Squared symmetric in-transit performance needed at an opening exchange.

    Each new component consumes d additional local attempts. Marginal local
    weights for M and H are proportional to those physical requirements.
    """
    if d < 0 or lag < 1 or not 0 < decay <= 1:
        raise ValueError("Check timing, decay and cost")
    fm, fh, um, uh = (z + d for z in (Q(1, 6), Q(2, 3), Q(1, 2), Q(1, 3)))
    gross = Q(9, 10) + harmonic([fm, fh]) / 10
    return (gross / decay) ** (2 * lag) * (fm * uh) / (um * fh)


def packed(values):
    return [a for v in values for a in Q(v).as_integer_ratio()]


def effects():
    timings = []
    for d in (Q(1, 4), Q(1, 4000), Q(0)):
        for lag in (1, 2, 8, 9, 45, 46):
            need = cutoff(d, lag)
            timings.append(
                [str(d), lag, round(sqrt(need), 8), round(sqrt(cutoff(d, lag, Q(9, 10))), 8)]
            )
    gates = {}
    for d in (Q(1, 4), Q(1, 4000), Q(0)):
        local = harmonic([Q(1, 6) + d, Q(2, 3) + d])
        together = harmonic([Q(1, 6) + d, Q(1, 3) + d])
        gates[str(d)] = [str(local), str(together)]
    return {
        "requirements": gates,
        "minimum_columns": ["per_component_design", "lag", "symmetric", "symmetric_with_decay"],
        "minimum": timings,
    }


def summarize(transition, assurance):
    table = transition["cases"]

    def exact(name):
        return [Q(v) for v in table[name]["exact"]]

    def case(name, level, keep=Q(1)):
        found = [
            r for r in assurance["checks"] if r[:4] == [name, str(level), str(level), str(keep)]
        ]
        if len(found) != 1:
            raise ValueError("Missing or duplicate guarantee")
        return Q(found[0][4])

    time = "one_period_shipping"
    base = exact("isolated")[0]
    optimum = exact(time)[0]
    if optimum <= base:
        raise ValueError("Missing gain")
    portions = {}
    for alpha, bill in (
        (Q(0), Q(1)),
        (Q(41, 100), Q(1)),
        (Q(42, 100), Q(1)),
        (Q(1), Q(1)),
        (Q(0), Q(999, 1000)),
        (Q(0), Q(99, 100)),
        (Q(0), Q(19, 20)),
    ):
        amount = case(time, alpha, bill)
        portions[f"{alpha}|{bill}"] = round(float((amount - base) / (optimum - base)), 9)
    budgets = []
    for name in (
        "paid_delay",
        "cheap_delay",
        time,
        "spread_delay",
        "paid_aged",
        "aged_1",
        "aged_2",
    ):
        w, _, _, f, z, *_ = exact(name)
        half = case(name, Q(1, 2))
        budgets.append([name, *[round(float(x), 7) for x in (f + z, w, half, half - f - z)]])
    by_tech = {}
    for n in ("paid", "cheap", "free", "spread"):
        name = {
            "paid": "paid_linked",
            "cheap": "cheap_linked",
            "free": "low_loss",
            "spread": "spread_linked",
        }[n]
        after = exact(name)
        solo = after[3] + after[4]
        by_tech[n] = [
            round(float(s), 9) for s in (solo, after[0], after[0] / solo - 1, 1 - solo / after[0])
        ]
    clock = (1, 5, 10, 11, 20, 40)
    copies = {str(p): [str(stock(p, n)) for n in clock] for p in (Q(1), Q(1, 1000), Q(0))}
    moving = {
        str(a): [round(float(stock(1, n, a)), 5) for n in clock]
        for a in (Q(1), Q(3, 2), Q(2), Q(3))
    }
    weights = {}
    for d in (Q(1, 4), Q(1, 2), Q(3, 4)):
        for g in (Q(6, 5), Q(3, 2), Q(2)):
            f, w = best(Q(1), g, d)
            weights[f"{d}|{g}"] = [str(f), str(w), str(f * w), str(f * w**5)]
    trade_cases = {
        f"{u}|{v}": trade(u, v)
        for u, v in (
            (Q(0), Q(1)),
            (Q(1), Q(1, 6)),
            (Q(1, 3), Q(1)),
            (Q(1), Q(1, 3)),
            (Q(1), Q(1)),
            (Q(3, 4), Q(1, 2)),
        )
    }
    certs = {
        "turnover": [int(stock(p, n)) for p in (Q(1, 1000), Q(0)) for n in (10, 11, 20)],
        "choices": packed([*best(Q(1), Q(6, 5), Q(1, 2)), *best(Q(1), Q(2), Q(1, 2))]),
        "three": packed([harmonic([Q(1, 6), Q(1, 3), Q(1, 6)])]),
        "trade": packed(
            [Q(str(trade_cases[k][key])) for k in ("1/3|1", "1|1/3") for key in trade_cases[k]]
        ),
        "comparison": packed(
            [
                exact("M_loss")[0],
                exact("H_loss")[0],
                exact("M_loss")[1],
                exact("H_loss")[2],
                exact("M_loss")[3],
                exact("H_loss")[4],
            ]
        ),
        "cases": packed(
            [
                base,
                optimum,
                case(time, Q(41, 100)),
                case(time, Q(42, 100)),
                case(time, 0, Q(99, 100)),
                case(time, 0, "maximize floor"),
            ]
        ),
        "ages": packed(
            [
                exact("two_period_shipping")[0],
                case("two_period_shipping", Q(1, 2)),
                case("aged_2", Q(1, 2)),
            ]
        ),
        "half": packed(
            [case(k, Q(1, 2)) for k in ("paid_delay", "cheap_delay", time, "spread_delay")]
        ),
        "intensity": packed(cutoff(d, 1) for d in (Q(1, 4), Q(1, 4000), Q(0))),
    }
    return {
        "periods": list(clock),
        "fixed": copies,
        "moving": moving,
        "continuation": weights,
        "per_attempt": trade_cases,
        "trade_columns": ["isolated", "joint", "increase_over_isolation", "share_lost_if_shut"],
        "design": by_tech,
        "assurance": portions,
        "half_delivery_columns": ["case", "both_local", "max", "half_protected", "gain"],
        "half_delivery": budgets,
        **effects(),
        "certificates": certs,
    }


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--root", type=Path)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    a = parser.parse_args()
    if a.root:
        verify_sources(a.root)
    results = summarize(read(HERE / "transition.json"), read(HERE / "assurance.json"))
    if a.write:
        TARGET.write_text(json.dumps(results, indent=2) + "\n")
    elif results != read(TARGET):
        raise ValueError("Check the dated schedules and service calculations")
    print(f"Compared {len(results['design'])} technologies, {len(results['minimum'])} thresholds")
