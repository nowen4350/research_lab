"""Spend reading time to recover a masked question field, then reorder unseen abstracts."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

from corpus import read_cache
from replay import PAYOFF, candidates, cases

LIMIT = 5
COST = 0.05
RULES = ("disease", "ask", "read_first", "plan")


@dataclass(frozen=True)
class Lists:
    basic: tuple[int, ...]
    detailed: tuple[int, ...]

    def after(self, seen):
        return [i for i in self.detailed if i not in self.basic[:seen]]


def prepare(group, papers):
    result = []
    for case in group:
        a, b, _ = candidates(papers, case)
        if min(len(a), len(b)) < LIMIT:
            raise ValueError("Not enough papers for this exercise")
        result.append((Lists(tuple(a[:LIMIT]), tuple(b[:LIMIT])), case.labels))
    return result


def learn(training, delay):
    """Solve an empirical decision tree with the prior uniform over training questions.

    A history records grades in reading order and when the lookup occurred, if ever.
    Query-specific lists are used to simulate outcomes, not shown as policy features.
    """
    if not training or not 1 <= delay < LIMIT:
        raise ValueError("Check the training set and time cost")
    decisions = {}

    def solve(rows, grades, switch):
        best = PAYOFF[max(grades, default=0)]
        left = LIMIT - len(grades) - (delay if switch is not None else 0)
        choices = {"stop": best}
        if left and best < 1:
            groups = defaultdict(list)
            for orders, labels in rows:
                if switch is None:
                    i = orders.basic[len(grades)]
                else:
                    i = orders.after(switch)[len(grades) - switch]
                groups[labels[i]].append((orders, labels))
            choices["read"] = -COST + sum(
                len(group) / len(rows) * solve(group, (*grades, g), switch)
                for g, group in groups.items()
            )
            if switch is None and left > delay:
                choices["ask"] = -COST * delay + solve(rows, grades, len(grades))
        action = max(choices, key=choices.get)
        decisions[grades, switch] = action
        return choices[action]

    expected = solve(training, (), None)
    return decisions, expected


def evaluate(rule, orders, reveal, delay, decisions):
    """Reveal only the next selected grade. Looking up a field buys no grade."""
    if rule not in RULES or not 1 <= delay < LIMIT:
        raise ValueError("Unknown policy or lookup cost")
    grades = ()
    opened = []
    switch = None
    units = 0
    fallback = False
    while units < LIMIT and 2 not in grades:
        action = "read"
        if rule == "plan":
            fallback |= (grades, switch) not in decisions
            action = decisions.get((grades, switch), "read")
        elif (
            switch is None
            and LIMIT - units > delay
            and (rule == "ask" or (rule == "read_first" and len(grades) == 1))
        ):
            action = "ask"
        if action == "stop":
            break
        if action == "ask":
            if switch is not None or LIMIT - units <= delay:
                raise ValueError("Lookup would leave no reading time")
            switch = len(grades)
            units += delay
            continue
        if switch is None:
            i = orders.basic[len(grades)]
        else:
            i = orders.after(switch)[len(grades) - switch]
        if i in opened:
            raise ValueError("Duplicate read")
        opened.append(i)
        grades = (*grades, reveal(i))
        units += 1
    return {
        "hit": int(2 in grades),
        "net": PAYOFF[max(grades, default=0)] - COST * units,
        "reads": len(opened),
        "asks": int(switch is not None),
        "fallback": int(fallback),
    }


def run(folder):
    header, records = read_cache(folder / "judged.jsonl.gz")
    train, test, _ = cases(folder, records)
    training = prepare(train, records)
    testing = prepare(test, records)
    report = {}
    for delay in range(1, LIMIT):
        decisions, expected = learn(training, delay)
        result = {"training_net": round(expected, 4), "first": decisions[(), None]}
        for policy in RULES:
            values = [
                evaluate(policy, order, labels.__getitem__, delay, decisions)
                for order, labels in testing
            ]
            result[policy] = {
                **{k: sum(v[k] for v in values) for k in ("hit", "reads", "asks", "fallback")},
                "net": round(mean(v["net"] for v in values), 4),
            }
        report[delay] = result
    output = {"snapshot": header["snapshot"], "cases": len(test), "result": report}
    (folder / "context.json").write_text(json.dumps(output, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
