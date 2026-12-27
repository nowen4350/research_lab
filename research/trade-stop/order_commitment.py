"""Exact order decisions. A plan can depend only on its observed signal."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

from posterior import distributions
from posterior_fast import certify

OUT = Path(__file__).with_name("commitment.json")
ORDER = 1_000_000
WEIGHTS = distributions()[0]
COUNTS = tuple(i for i, w in enumerate(WEIGHTS) if w)
STATES = tuple(product(COUNTS, repeat=2))
SPLITS = tuple(range(2, 10))
SIGNALS = {
    "none": lambda k, j: (),
    "copper": lambda k, j: k,
    "steel": lambda k, j: j,
    "both": lambda k, j: (k, j),
}


def laws():
    w = WEIGHTS
    # Place as much as possible on k+j=10 for each of the low rows.
    # Symmetry preserves both margins. The old transport check verifies tightness.
    low = dict.fromkeys(STATES, 0)
    for k in COUNTS:
        m = min(w[k], w[10 - k]) if k <= 8 else 0
        if m:
            low[k, 10 - k] = m
        low[k, k] += w[k] - m
    certify(low, w, True)
    return {
        "independent": {(k, j): w[k] * w[j] for k, j in STATES},
        "equal": {(k, k): w[k] for k in COUNTS},
        "opposite": {(k, 20 - k): w[k] for k in COUNTS},
        "least_favorable": {pair: m for pair, m in low.items() if m},
    }


def stocks(k, j):
    return 6_400_000_000 + k * 1_000_000, 10_000_000_000 + j * 7_000_000


def mix(t):
    return (390_000_000 - 1_000_000 * t + 719) // 720


def completes(a, k, j):
    c, s = stocks(k, j)
    b = ORDER - a
    return 6070 * a + 6790 * b <= c and 12480 * a + 7230 * b <= s


def capacity(c, s):
    """Largest feasible order with both counts visible and unrestricted mix."""
    lo, hi = 0, ORDER + 1
    while hi - lo > 1:
        q = (lo + hi) // 2
        if max(0, (6790 * q - c + 719) // 720) <= min(q, (s - 7230 * q) // 5250):
            lo = q
        else:
            hi = q
    return lo


def cancellations(a, c, s, flexible):
    """Units lost with at most a of A and ORDER-a of B. See CoolingMix.cancellable."""
    return ORDER - min(flexible, (c + 720 * a) // 6790, (s + 5250 * (ORDER - a)) // 12480)


def plans():
    # Outside the interval one cap cannot bind even at the smallest stocks.
    c, s = stocks(min(COUNTS), min(COUNTS))
    return range((s - 7230 * ORDER) // 5250, (6790 * ORDER - c + 719) // 720 + 1)


def decide(table, signal, loss, menu=SPLITS):
    """Minimize expected loss, choosing one plan per indistinguishable group."""
    cells = defaultdict(list)
    for (k, j), mass in table.items():
        cells[SIGNALS[signal](k, j)].append((k, j, mass))
    if loss == "miss":
        actions = tuple(map(mix, menu))

        def cost(a, group):
            return sum(m for k, j, m in group if not completes(a, k, j))
    elif loss == "unbuilt" and menu == SPLITS:
        actions = plans()
        for key, group in cells.items():
            cells[key] = [(*stocks(k, j), capacity(*stocks(k, j)), m) for k, j, m in group]

        def cost(a, group):
            return sum(m * cancellations(a, c, s, q) for c, s, q, m in group)
    else:
        raise ValueError("Unsupported loss or plan restriction")
    decisions = {key: min((cost(a, rows), a) for a in actions) for key, rows in cells.items()}
    return Fraction(sum(z for z, _ in decisions.values()), sum(table.values())), {
        key: a for key, (_, a) in decisions.items()
    }


def strip_mass(menu):
    covered = mass = 0
    for t in menu:
        steel = sum(WEIGHTS[11 - t :])
        mass += sum(WEIGHTS[t:]) * (steel - covered)
        covered = steel
    return mass


def menu_curve(table):
    """Check every menu by bills against the formula used in Lean."""
    curve = []
    for n in range(1, len(SPLITS) + 1):
        scores = {}
        for menu in combinations(SPLITS, n):
            mass = sum(
                m for (k, j), m in table.items() if any(completes(mix(t), k, j) for t in menu)
            )
            if mass != strip_mass(menu):
                raise ValueError(f"Bill and strip scores disagree for {menu}")
            scores[menu] = mass
        best = max(scores.values())
        curve.append({"mass": best, "menus": [list(ts) for ts, m in scores.items() if m == best]})
    return curve


def report_game(table):
    """The sender sees both counts and may report k or k+1 after seeing the rule."""

    def row(k, t, u):
        return sum(
            table[k, j] for j in COUNTS if completes(mix(t), k, j) and completes(mix(u), k, j)
        )

    def guarantee(rule):
        return sum(row(k, rule(k), rule(k + 1)) for k in COUNTS)

    # The two policy choices straddling each row share a report with the next row.
    # Keep the best prefix for each last action. No threshold formula enters the search.
    best = dict.fromkeys(SPLITS, 0)
    for k in COUNTS:
        best = {u: max(best[t] + row(k, t, u) for t in SPLITS) for u in SPLITS}
    guarded = guarantee(lambda r: min(9, max(2, r - 1)))
    if guarded != max(best.values()):
        raise ValueError("One-lot allowance is suboptimal")
    return {"trusting": guarantee(lambda r: min(9, r)), "guarded": guarded}


def run():
    tables = laws()
    independent = tables["independent"]
    result = {
        "tails": [sum(WEIGHTS[t:]) for t in SPLITS],
        "mixes": list(map(mix, SPLITS)),
        "total": sum(independent.values()),
        "weights": [WEIGHTS[k] for k in COUNTS],
        **report_game(independent),
        "menus": menu_curve(independent),
        "decisions": [],
    }
    for loss in ("miss", "unbuilt"):
        for law, table in tables.items():
            if loss == "unbuilt" and law != "independent":
                continue
            for signal in SIGNALS:
                expected, policy = decide(table, signal, loss)
                row = dict(law=law, signal=signal, loss=loss, expected_loss=str(expected))
                if signal == "none":
                    row["a"] = policy[()]
                result["decisions"].append(row)
    return result


def headline(result):
    """Render the two linked tables from named questions, including their units."""
    risks = {
        (row["law"], row["signal"], row["loss"]): Fraction(row["expected_loss"])
        for row in result["decisions"]
    }
    lines = [
        "| Pairing | Fixed mix | Copper known | Steel known | Both known |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for law in laws():
        values = [f"{1 - float(risks[law, s, 'miss']):.2%}" for s in SIGNALS]
        lines.append(f"| {law.replace('_', ' ').capitalize()} | " + " | ".join(values) + " |")
    units = [f"{float(risks['independent', s, 'unbuilt']):.2f}" for s in SIGNALS]
    lines.extend(
        [
            "",
            "| Expected units unbuilt | Fixed mix | Copper known | Steel known | Both known |",
            "| --- | ---: | ---: | ---: | ---: |",
            "| Independent | " + " | ".join(units) + " |",
        ]
    )
    lines.extend(
        [
            "",
            "| One possible extra lot in the report | Complete orders under independence |",
            "| --- | ---: |",
            f"| Trust the report | {result['trusting'] / result['total']:.2%} |",
            f"| Allow for one extra lot | {result['guarded'] / result['total']:.2%} |",
        ]
    )
    return "\n".join(lines)


def check_note(result, note):
    if note.count(headline(result)) != 1:
        raise ValueError("Recheck the pairing, information and loss tables in commitment.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = run()
    if args.write:
        OUT.write_text(json.dumps(result, indent=2) + "\n")
    elif result != json.loads(OUT.read_text()):
        raise SystemExit("Recheck questions, losses and menus against commitment.json")
    if not args.write:
        check_note(result, OUT.with_suffix(".md").read_text())
    print(headline(result))
    print(
        f"Checked {len(result['decisions'])} decisions and {2 ** len(SPLITS) - 1} menus"
        f" across {len(STATES)} count pairs"
    )
