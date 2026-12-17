"""Compare policies as the number of permitted questions increases."""

import argparse
from pathlib import Path

from voi import Problem, State, action_values, evaluate, learn, planner

CASES = Path(__file__).with_name("cases")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", help="Built-in case name or path to a JSON file")
    parser.add_argument(
        "--given",
        action="append",
        default=[],
        metavar="QUESTION=ANSWER",
        help="Condition a case on an existing observation. Repeat as needed.",
    )
    parser.add_argument("--budget", type=int, help="Maximum number of new questions to consider")
    parser.add_argument("--trace", action="store_true", help="Print branches of the optimal policy")
    parser.add_argument(
        "--episodes", type=int, default=0, help="Train Q-learning for N episodes per budget"
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--runs",
        type=int,
        default=1,
        help="Average learned returns over consecutive seeds starting at --seed",
    )
    args = parser.parse_args()
    if args.runs < 1 or (args.runs != 1 and not args.episodes):
        parser.error("--runs needs a positive count and --episodes")
    if args.episodes < 0 or (args.budget is not None and args.budget < 0):
        parser.error("episodes and budget must be nonnegative")
    if args.given and not args.case:
        parser.error("--given requires a case")
    evidence = {}
    for item in args.given:
        question, sep, answer = item.partition("=")
        if not sep or not question or question in evidence:
            parser.error("supply each observation once as --given QUESTION=ANSWER")
        evidence[question] = answer
    paths = sorted(CASES.glob("*.json"))
    if args.case:
        paths = [next((p for p in paths if p.stem == args.case), Path(args.case))]
    if not paths:
        parser.error("no cases found")
    for path in paths:
        try:
            problem = Problem.load(path)
            if evidence:
                problem = problem.given(evidence)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            parser.error(f"{path}: {exc}")
        optimal = planner(problem)
        greedy = planner(problem, greedy=True)
        scores = action_values(problem)
        stop = max(scores(State(0)).values())
        print(f"\n{path.stem}   (stop now = {float(stop):.2f})")
        heading = "limit   first move       mean asks    cost     net    gain   greedy"
        if args.episodes:
            heading += "  learned     gap   optimal runs"
        print(heading)
        horizon = len(problem.costs)
        if args.budget is not None:
            horizon = min(horizon, args.budget)
        for limit in range(horizon + 1):
            first = optimal(State(limit))
            result = evaluate(problem, limit, optimal)
            baseline = evaluate(problem, limit, greedy)
            line = (
                f"{limit:5}   {first:16} {float(result.questions):9.2f}"
                f" {float(result.cost):7.2f} {float(result.net):7.2f}"
                f" {float(result.net - stop):7.2f} {float(baseline.net):8.2f}"
            )
            if args.episodes:
                returns = []
                for seed in range(args.seed, args.seed + args.runs):
                    policy = learn(problem, limit, args.episodes, seed)
                    returns.append(evaluate(problem, limit, policy).net)
                mean = sum(returns) / args.runs
                line += f" {float(mean):8.2f} {float(result.net - mean):7.2f}"
                line += f"   {returns.count(result.net)}/{args.runs}"
            print(line)
            if args.trace:
                options = scores(State(limit))
                order = sorted(options, key=options.__getitem__, reverse=True)
                print(
                    "        values    " + "  ".join(f"{a}={float(options[a]):.2f}" for a in order)
                )
                for path_taken, probability in result.paths.items():
                    print(f"        {float(probability):6.1%}  {' -> '.join(path_taken)}")


if __name__ == "__main__":
    main()
