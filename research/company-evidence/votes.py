"""Test agreement among three deterministic matchers on previously scored profiles."""

import argparse
import json
from collections import Counter
from pathlib import Path

import duckdb
from network import HERE, build

RULES = ("name", "zip", "strict")


def audit(records):
    counts = {k: Counter() for k in (*RULES, "majority", "unanimous")}
    mistakes = [0, 0, 0]
    overlapping = 0
    for truth, *votes in records:
        ballots = Counter(v for v in votes if v is not None)
        jointly_wrong = sum(v is not None and v != truth for v in votes)
        overlapping += jointly_wrong >= 2
        for i, v in enumerate(votes):
            mistakes[i] += v is not None and v != truth
        for method, proposal in zip(RULES, votes, strict=True):
            counts[method][
                "defer" if proposal is None else "right" if proposal == truth else "wrong"
            ] += 1
        for method, required in [("majority", 2), ("unanimous", 3)]:
            winner = next((v for v, n in ballots.items() if n >= required), None)
            counts[method][
                "defer" if winner is None else "right" if winner == truth else "wrong"
            ] += 1
    n = counts["name"].total()
    if not n:
        raise ValueError("No profiles to review")
    a, b, c = mistakes
    expected = (a * b + b * c + c * a) / n - 2 * a * b * c / n**2
    return dict(
        profiles=n,
        scores={k: {x: v[x] for x in ("right", "wrong", "defer")} for k, v in counts.items()},
        two_or_more_errors=overlapping,
        independent_marginal_expectation=round(expected, 3),
    )


def run(root):
    with duckdb.connect(
        config={"threads": 3, "memory_limit": "7GB", "max_temp_directory_size": "0B"}
    ) as db:
        build(db, root)
        records = db.sql("""SELECT id,by_name,by_address,strict_address
           FROM queries LEFT JOIN ranks USING(q)""").fetchall()
        return {"all": audit(records), "any_vote": audit(r for r in records if any(r[1:]))}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = run(args.root)
    if args.check and result != json.loads((HERE / "votes.json").read_text()):
        raise SystemExit("Vote counts changed")
    print(json.dumps(result, indent=2))
