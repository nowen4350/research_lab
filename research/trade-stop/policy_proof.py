"""Independent, small exact checks for the four applications in policy-proof.md."""

import argparse
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULT = HERE / "policy-proof.json"


def orders(snapshot):
    """Compare physical summaries only. Bids need not match."""
    metrics = (
        "vehicle_millidays",
        "household_electronics_millidays",
        "investment_electronics_millidays",
        "filled_change_bp",
    )
    cases = windows = changed = 0
    for year, group in snapshot.items():
        for name, experiment in group.items():
            if name in {"buyers", "inputs"}:
                continue
            cases += 1
            protected = experiment["book"]["due_first"]
            for x, y in zip(experiment["fixed"], protected, strict=True):
                windows += 1
                if any(x[m] != y[m] for m in metrics):
                    raise ValueError(f"Physical mismatch in {year} {name}")
                changed += x["requested_change_bp"] != y["requested_change_bp"]
    if (cases, windows) != (12, 23):
        raise ValueError("Incomplete experiment roster")
    return {"cases": cases, "windows": windows, "different_requests": changed}


def solve(payoffs, fixed=None):
    """Best buyer mix against the worse column of a 2 by 2 payoff matrix."""
    (aa, ab), (ba, bb) = payoffs
    candidates = [F(0), F(1)]
    slope = aa - ba - ab + bb
    if slope and 0 <= (bb - ba) / slope <= 1:
        candidates.append((bb - ba) / slope)
    if fixed is not None:
        candidates = [fixed]
    return max((min(p * aa + (1 - p) * ba, p * ab + (1 - p) * bb), p) for p in candidates)


def retry(n, survival=F(1), fixed=None):
    """Backward induction at the weakest rates. A miss leaves one fewer try."""
    if n < 1 or not 0 < survival <= 1 or (fixed is not None and not 0 <= fixed <= 1):
        raise ValueError("Invalid retry problem")
    value = F(0)
    for _ in range(n):
        a = value + (1 - value) * survival * F(3, 4)
        b = value + (1 - value) * survival * F(1, 2)
        value, mix = solve(((a, value), (value, b)), fixed)
    return value, mix


def compare(n, survival=F(1), persistent=False):
    # If the initial loss lasts until the deadline, the entire live game is conditional.
    weight, per_try = (survival, F(1)) if persistent else (F(1), survival)
    best, mix = retry(n, per_try)
    fair, _ = retry(n, per_try, F(1, 2))
    return {"mix": mix, "best": weight * best, "fair": weight * fair, "ratio": fair / best}


def put(s):
    return max(F(100) - s, F(0))


def exercise():
    """Enumerate every distinct pure plan. Evaluate the forbidden preview separately."""
    spot, discount = F(90), F(9, 10)
    moves = [(F(2, 3), F(4, 3)), (F(1, 3), F(2, 3))]
    plans = {"stop": put(spot)}
    preview = F(0)
    for plan in product(("stop", "wait"), repeat=2):
        value = F(0)
        for (p, x), (q, y) in product(moves, repeat=2):
            now = put(spot * x)
            later = discount * put(spot * x * y)
            choice = plan[0] if x > 1 else plan[1]
            value += discount * p * q * (later if choice == "wait" else now)
            if plan == ("wait", "wait"):
                preview += discount * p * q * max(now, later)
        plans["/".join(plan)] = value
    return {"plans": plans, "best": max(plans.values()), "preview": preview}


def one_step(q, up, down, discount):
    """Spot 60. Test the pricing identity separately from the reciprocal condition."""
    if not (0 <= q <= 1 and min(discount, up, down) > 0):
        raise ValueError("Invalid transition")
    if discount * (q * up + (1 - q) * down) != 60:
        raise ValueError("Discounted mean differs from spot")
    hold = discount * (q * put(up) + (1 - q) * put(down))
    return {
        "reciprocal_factor": 60 * discount * (q / up + (1 - q) / down),
        "hold": hold,
        "stop_ratio": put(60) / max(hold, put(60)),
    }


def build():
    return {
        "protected": orders(json.loads((HERE / "order-agents.json").read_text())),
        "retry": {str(n): compare(n) for n in (7, 8, 9)},
        "reset": {str(n): compare(n, F(9, 10)) for n in (8, 9)},
        "persistent": compare(8, F(9, 10), True),
        "exercise": exercise(),
        "envelope": {
            "cap": F(2500, 60),
            "uniform_ratio": put(60) / F(2500, 60),
            "rare_up": one_step(F(1, 100), F(2250), F(50), F(5, 6)),
            "exception": one_step(F(1, 2), F(130), F(10, 3), F(9, 10)),
        },
    }


def check_sources(directory):
    from data.evidence import anchors, archived, read

    docs = read(HERE / "policy-readings.json")["documents"]
    if set(docs) != {"put", "games", "mdp"}:
        raise ValueError("Unexpected sources")
    for key, record in docs.items():
        anchors(archived(directory, key, record), record)
    print(len(docs), "sources and", sum(len(v["checks"]) for v in docs.values()), "passages")


def render():
    return json.dumps(build(), default=lambda x: [x.numerator, x.denominator], indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        check_sources(args.evidence)
    result = render()
    if args.save:
        RESULT.write_text(result)
    elif RESULT.read_text() != result:
        raise SystemExit("Changed exact results")
    print("Checked protected orders, retry strategies, exercise plans and the price bound.")


if __name__ == "__main__":
    main()
