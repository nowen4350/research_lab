"""Locked comparisons of product exports with deliveries in the reporting economy."""

from decimal import Decimal

SKIP = {"IR", "IQ", "KW", "BH", "QA", "SA", "AE", "CN"}
MINIMUM = 5
MONTHS = ((4, 5, 6), (7, 8, 9))
KEYS = ("REFGROUT", "TOTDEMO", "TOTEXPSB")


def hit(pair):
    if pair is None:
        return False
    old, new = pair
    return (
        min(old[k] for k in KEYS) >= Decimal(25)
        and old["REFGROUT"] - new["REFGROUT"] >= 25
        and 100 * new["REFGROUT"] <= 95 * old["REFGROUT"]
    )


def protected(pair):
    old, new = pair
    return new["TOTDEMO"] * old["TOTEXPSB"] > new["TOTEXPSB"] * old["TOTDEMO"]


def sample(pairs):
    return sorted(place for place, row in pairs.items() if place not in SKIP and hit(row[0]))


def classify(pairs):
    cohort = sample(pairs)
    second = [
        p for p in cohort if pairs[p][1] is not None and min(pairs[p][1][0][k] for k in KEYS) >= 25
    ]

    def vote(names, idx):
        if len(names) < MINIMUM:
            return "open"
        votes = sum(protected(pairs[k][idx]) for k in names)
        return "pass" if 2 * votes > len(names) else "fail"

    return {
        "onset": vote(cohort, 0),
        "persistence": vote(second, 1) if len(second) * 5 >= 4 * len(cohort) else "open",
    }
