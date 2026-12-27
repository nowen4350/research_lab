"""What does narrow economic engagement reveal? Keep opinion separate from payoffs."""

import argparse
from fractions import Fraction as Q
from pathlib import Path

from data.evidence import Text, anchors, archived, normalized, read

HERE = Path(__file__).resolve().parent
INPUT = HERE / "forum-inputs.json"
OUTPUT = HERE / "forum-results.json"


def overlap(a, b, n=10000):
    if not 0 <= a <= n or not 0 <= b <= n:
        raise ValueError("Different opinion denominators")
    return [max(0, a + b - n), min(a, b)]


def survey(shares):
    a, b, c = shares
    bound = overlap(a - 5, b - 5)[0]
    return {
        "apec_and_reject": overlap(a, b),
        "apec_and_oppose": overlap(a, c),
        "rounding_low": [bound, overlap(a - 5, c - 5)[0]],
        "conditional_majority_slack": 2 * bound - (a - 5),
        "stress_low": [overlap(a - 304, u - 304)[0] for u in [b, c]],
    }


def game(gain, prior=Q(1, 3), premium=1, damage=5, benefit=2, flexible=1, firm=8):
    """Narrow participation under a standing backup after refusal. Return strict regimes."""
    if not (0 < prior < 1 and 0 < premium < damage and benefit > 0 and gain > flexible + benefit):
        raise ValueError("Need a flexible type who always participates and a useful backup")
    threshold = Q((1 - prior) * premium, prior * (damage - premium))
    cost = Q(firm - gain, benefit)
    if cost in (0, 1) or threshold == 1:
        raise ValueError("Boundary may have several best replies")
    if cost > 1:
        x, y = Q(0), Q(1)
    elif threshold > 1:
        x, y = Q(1), Q(1)
    elif cost < 0:
        x, y = Q(1), Q(0)
    else:
        x, y = threshold, cost
    volume = (1 - prior) + prior * x
    backup = 1 - volume * y
    return {
        "total_backup": str(backup),
        "expected_cost": str(premium * backup + prior * x * y * damage),
        "gain": str(gain),
        "net_cost": str(cost),
        "threshold": str(threshold),
        "firm_participation": str(x),
        "participation": str(volume),
        "firm_given_participation": str(prior * x / volume),
        "backup_given_participation": str(1 - y),
    }


def evidence(root, ledger):
    for key, doc in ledger["documents"].items():
        path = archived(root, key, doc)
        if doc.get("encoding") == "gb18030":
            parser = Text()
            parser.feed(path.read_text(encoding="gb18030"))
            parser.close()
            text = normalized(" ".join(parser.parts), True)
            if not doc["checks"] or any(
                normalized(v["text"], True) not in text for v in doc["checks"]
            ):
                raise ValueError(f"Check translated source {key}")
        else:
            anchors(path, doc, compact=True)


def calculate(ledger):
    shares = ledger["basis_points"]
    return {
        "basis_points": shares,
        "bounds": survey(shares),
        "strategic": [game(s) for s in (5, Q(13, 2), Q(15, 2), 9)],
        "low_prior": game(Q(13, 2), prior=Q(1, 10)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    files = read(INPUT)
    if args.root:
        evidence(args.root, files)
        print(
            "Checked",
            len(files["documents"]),
            "documents and",
            sum(len(v["checks"]) for v in files["documents"].values()),
            "passages",
        )
    if calculate(files) != read(OUTPUT):
        raise ValueError("Review the survey margins and strategic responses")
    print("Three opinion margins and five strategic comparisons matched")
