"""Check a constrained answer against a named scope and a real citation witness."""

import re
from dataclasses import dataclass

from pairs import Observations, Pair
from plan import Plan


@dataclass(frozen=True)
class Claim:
    topic: str
    source: int
    pair: Pair
    year: int

    def english(self):
        a, b = self.pair
        return f"In {self.topic}, paper {self.source} cited both {a} and {b} in {self.year}."

    @classmethod
    def parse(cls, text):
        match = re.fullmatch(
            r"In ([a-z]+), paper ([1-9][0-9]*) cited both "
            r"([1-9][0-9]*) and ([1-9][0-9]*) in ([0-9]{4})\.",
            text.strip(),
        )
        if not match:
            raise ValueError(
                "Expected a scoped citation claim with two papers, a witness and a year"
            )
        topic, source, a, b, year = match.groups()
        left, right = sorted((int(a), int(b)))
        return cls(topic, int(source), (left, right), int(year))


def verify(claim: Claim, plan: Plan, selected: list[Pair], observed: Observations):
    """Only the claim is supplied by the agent. Ranking and source lists come from the lab."""
    if claim.topic != plan.search.history.topic or observed.history != plan.search.history:
        raise ValueError("Claim is outside the search topic or history")
    if observed.through != plan.through:
        raise ValueError("The program has no matching observation period")
    if not observed.index.eligible(*claim.pair) or claim.pair not in selected:
        raise ValueError("That pair was not selected by this search")
    # Check the source record directly, independently of the aggregated pair counts.
    record = observed.records.get(claim.source)
    if not record or record.year != claim.year:
        raise ValueError("Witness missing or dated outside the asserted year")
    if not record.refs.issuperset(claim.pair):
        raise ValueError("The named paper does not have both references in the supplied data")
    return claim.english()
