"""Sensitivity check. Vary which false positives the second source resolves."""

from fractions import Fraction

from voi import Problem, World, evaluate, planner


def patient(caught: int) -> Problem:
    """Scale the patient table by 100. Keep both source-by-outcome margins fixed."""
    if not 0 <= caught <= 100:
        raise ValueError("caught must be between 0 and 100")
    rows = (
        # weight, report, note, utility of changing
        (300, "uncertain", "positive", 10),
        (900, "uncertain", "negative", 10),
        (caught, "excluded", "positive", -10),
        (100 - caught, "uncertain", "positive", -10),
        (1000 - caught, "excluded", "negative", -10),
        (1700 + caught, "uncertain", "negative", -10),
    )
    worlds = tuple(
        World(n, {"report": report, "note": note}, {"continue": 0, "change": value})
        for n, report, note, value in rows
        if n
    )
    return Problem({"report": Fraction(1, 5), "note": Fraction(1, 5)}, worlds)


if __name__ == "__main__":
    print("False positives caught   one question   up to two   mean asks")
    for caught in (0, 8, 9, 25, 50, 75, 100):
        problem = patient(caught)
        policy = planner(problem)
        one = evaluate(problem, 1, policy)
        two = evaluate(problem, 2, policy)
        print(
            f"{caught:>21}% {float(one.net):14.4f} {float(two.net):11.4f}"
            f" {float(two.questions):11.2f}"
        )
