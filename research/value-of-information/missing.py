"""How much does the distinction between 'no' and 'unknown' change the first lookup?"""

from voi import Problem, State, World, action_values, planner


def example(coverage: int, *, collapse: bool) -> Problem:
    """Synthetic binary question, with recording independent of truth and both readings."""
    if type(coverage) is not int or not 0 <= coverage <= 100:
        raise ValueError("Coverage must be an integer percentage")
    worlds = []
    for truth, other, weight in [("yes", "no", 6), ("no", "yes", 4)]:
        # 90% accurate when recorded, 70% accurate on the independent review.
        record = [(truth, 9 * coverage), (other, coverage), ("unknown", 10 * (100 - coverage))]
        for answer, frequency in record:
            if not frequency:
                continue
            if collapse and answer == "unknown":
                answer = "no"
            for review, chance in [(truth, 7), (other, 3)]:
                worlds.append(
                    World(
                        weight * frequency * chance,
                        {"record": answer, "review": review},
                        {truth: 100, other: 0},
                    )
                )
    return Problem({"record": 2, "review": 3}, tuple(worlds))


if __name__ == "__main__":
    print("recorded     missing      record   review   first move")
    for coverage in (0, 30, 50, 58, 100):
        for collapse in [False, True]:
            problem = example(coverage, collapse=collapse)
            state = State(1)
            scores = action_values(problem)(state)
            label = "as no" if collapse else "unknown"
            print(
                f"{coverage:>7}%     {label:<8}   {float(scores['record']):>6.1f}   "
                f"{float(scores['review']):>6.1f}   {planner(problem)(state)}"
            )
