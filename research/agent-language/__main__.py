"""Check a program, run a single search, or reproduce the literature replay."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from claims import Claim, verify
from cohort_claims import check_cohort
from distinct import Counts
from pair_study import HERE, read_cache, study
from pairs import Index, Observations, Paper
from plan import compile_plan


def example():
    """All numbers and titles here are invented. Only the first pair shares a neighbor."""
    records = [
        Paper(10, 2008, "Survey methods", frozenset()),
        Paper(11, 2012, "Measuring reading time", frozenset()),
        Paper(12, 2013, "Estimating reading time", frozenset()),
        Paper(13, 2014, "Label quality", frozenset()),
    ]
    for i, refs in enumerate(((11, 10), (12, 10), (13,))):
        for j in range(3):
            records.append(Paper(100 + 3 * i + j, 2015 + j, "Example report", frozenset(refs)))
    records.append(Paper(201, 2022, "A later paper", frozenset({11, 12})))
    records.append(Paper(202, 2025, "Another paper", frozenset({13})))
    return records


def run(text, cache=None, claim=None):
    plan = compile_plan(text)
    s = plan.search
    if claim is not None and plan.through is None:
        raise ValueError("A candidate search cannot verify a later claim")
    parsed = Claim.parse(claim) if claim is not None else None
    if cache:
        snapshot, screens = read_cache(cache, plan.through or s.history.cutoff)
        papers = screens[s.history.topic]
    else:
        snapshot = "synthetic, identifiers are invented"
        papers = example()
    index = Index(s.history, papers)
    total, selections = index.rank([s])
    selected = selections[s]
    result = {
        "snapshot": snapshot,
        "program": plan.english().splitlines(),
        "eligible_pairs": total,
        "selected": [index.evidence(pair) for pair in selected],
    }
    if plan.through is None:
        return result
    obs = Observations(index, papers, plan.through)
    check = obs.check(plan, selected)
    first = check.pop("first")
    for row, witness in zip(result["selected"], first, strict=True):
        if witness is None:
            row["observation"] = "No joint citation observed in this screen and period."
        else:
            year, source = witness
            proof = Claim(index.history.topic, source, tuple(row["pair"]), year)
            row["observation"] = verify(proof, plan, selected, obs)
    result["counts"] = check
    if parsed:
        result["verified"] = verify(parsed, plan, selected, obs)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    demo = commands.add_parser("demo", help="run a synthetic example without any downloads")
    demo.add_argument("--claim")
    count = commands.add_parser("count", help="bound distinct people in three aggregate reports")
    count.add_argument("program", type=Path)
    count.add_argument("--claim")
    cohort = commands.add_parser("cohort", help="check one claim against reviewed aggregate counts")
    cohort.add_argument("claim")
    compile_cmd = commands.add_parser("compile", help="parse and print the checked program")
    compile_cmd.add_argument("program", type=Path)
    execute = commands.add_parser("run", help="run one program against a local title screen")
    execute.add_argument("program", type=Path)
    execute.add_argument("cache", type=Path)
    execute.add_argument("--claim")
    replay = commands.add_parser("study", help="run the fixed benchmark on a local title screen")
    replay.add_argument("cache", type=Path)
    replay.add_argument(
        "destination", type=Path, nargs="?", help="omit with --check for a temporary replay"
    )
    replay.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "study":
            if args.destination is not None:
                study(args.cache, args.destination, args.check)
            elif args.check:
                with TemporaryDirectory() as folder:
                    study(args.cache, Path(folder) / "study", True)
            else:
                parser.error("Provide a destination or use --check to verify in temporary storage")
        elif args.command == "count":
            print(json.dumps(Counts.parse(args.program.read_text()).solve(args.claim), indent=2))
        elif args.command == "cohort":
            print(json.dumps(check_cohort(args.claim), indent=2))
        elif args.command == "compile":
            print(compile_plan(args.program.read_text()).english(), end="")
        elif args.command == "run":
            print(json.dumps(run(args.program.read_text(), args.cache, args.claim), indent=2))
        else:
            text = (HERE / "biliary.plan").read_text().replace("Keep 20 pairs.", "Keep 1 pair.")
            print(json.dumps(run(text, claim=getattr(args, "claim", None)), indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
