"""Known rates, unknown next result. A two-stage review queue using published counts."""

import json
from dataclasses import dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class Stream:
    flags: int
    referred: int
    confirmed: int

    def __post_init__(self):
        if not (0 <= self.confirmed <= self.referred <= self.flags and self.flags > 0):
            raise ValueError("Need nested confirmation, referral and screening counts")

    def value(self, same, fewer, cost):
        """Continue after a negative screen with all slots or after referral with one fewer."""
        return same + (self.confirmed - self.referred * (same - fewer)) / self.flags - cost


# PMID 38466390, Results, Deep learning–based image processing and Review.
A = Stream(3942, 28, 21)
B = Stream(1347, 19, 14)
MIX = Stream(A.flags + B.flags, A.referred + B.referred, A.confirmed + B.confirmed)


def plan(screens, reviews, streams, *, cost=0.0):
    """Return first choice and value. Each referral consumes one mandatory review."""
    if not streams or min(screens, reviews, cost) < 0 or "stop" in streams:
        raise ValueError("Need streams and nonnegative budgets and cost")
    # The frontier at n screens remaining depends only on the one at n-1.
    reviews = min(reviews, screens)
    old = [0.0] * (reviews + 1)
    choice = "stop"
    for _ in range(screens):
        new = [0.0]
        for k in range(1, reviews + 1):
            options = {"stop": 0.0}
            for name, stream in streams.items():
                options[name] = stream.value(old[k], old[k - 1], cost)
            choice = max(options, key=options.get)
            new.append(options[choice])
        old = new
    return choice, old[-1]


def comparison():
    out = {}
    for slots in (3, 5, 6, 7, 10):
        first, best = plan(1000, slots, {"A": A, "B": B})
        changed, _ = plan(1000, slots, {"A": replace(A, confirmed=20), "B": B})
        fixed = {
            name: round(plan(1000, slots, {name: s})[1], 6)
            for name, s in (("mix", MIX), ("A", A), ("B", B))
        }
        out[str(slots)] = {
            "first": first,
            "optimal": round(best, 6),
            **fixed,
            "first_with_one_less_A_confirmation": changed,
        }
    return out


if __name__ == "__main__":
    results = comparison()
    if results != json.loads(Path(__file__).with_name("capacity.json").read_bytes()):
        raise SystemExit("Review queue differs from the recorded results")
    for k, row in results.items():
        print(
            f"{k:>2} slots, start {row['first']}, expected {row['optimal']:.4f}, "
            f"mixed queue {row['mix']:.4f}"
        )
