"""Add an explicit noun form after the frozen test. Preserve its scope and quantifier."""

import re

import cohort_claims as first

FORM = re.compile(
    rf"(?P<basis>{first.BASIS}), an overlap of "
    rf"(?P<quantity>exactly|at least|at most) (?P<k>{first.NUMBER}) "
    rf"(?:people|patients?|participants?|person) between "
    rf"(?P<pair>the {first.SCOPE} cohorts (?:in|from) {first.ID} and {first.ID}) "
    r"is (?P<modal>possible|impossible|necessary)\.",
    re.ASCII | re.IGNORECASE,
)
VERB = {"possible": "could", "impossible": "could not", "necessary": "must"}


def check_cohort(text, tables=None):
    """Only an entire, unambiguous sentence is eligible for conversion."""
    normalized = " ".join(text.split())
    match = FORM.fullmatch(normalized) if len(normalized) <= 500 else None
    if not match:
        return first.check_cohort(text, tables)
    verb = VERB[match["modal"].lower()]
    sentence = (
        f"{match['basis']}, {match['pair']} {verb} share {match['quantity']} "
        f"{match['k']} participants."
    )
    return {**first.check_cohort(sentence, tables), "checked_as": sentence}
