"""Reproduce the policy comparisons from the locked individual scores and enacted lists."""

from retaliation_baskets import basket
from retaliation_challenge import challenge
from retaliation_crossfit import crossfit
from retaliation_match import evaluate_pairs
from retaliation_score import join, menu, score


def comparisons(records, maps):
    results = score(records, maps)
    pairs = {}
    stress = {}
    for i, case in enumerate(("both", "canada")):
        for strict in (False, True):
            rows = menu(join(records, maps, case), case, strict=strict)
            key = f"{case}_{int(strict)}"
            for narrow in (False, True):
                pairs[f"{key}_{int(narrow)}"] = evaluate_pairs(rows, strict, narrow)
            obj = stress[key] = {"fit": crossfit(rows, strict)}
            for j, by in enumerate(("chapter", "heading", "band", "history")):
                obj[by] = basket(rows, strict, by, 401 + 100 * i + 10 * int(strict) + j)
    return {
        "composition": results,
        "pairs": pairs,
        "stress": stress,
        "adverse": challenge(records, maps),
    }
