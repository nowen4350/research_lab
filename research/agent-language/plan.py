"""A deliberately small English grammar. Only declared operations reach the search."""

import re
from dataclasses import dataclass
from enum import StrEnum


class Ranking(StrEnum):
    POPULARITY = "popularity"
    TITLES = "titles"
    NEIGHBORS = "neighbors"
    BOTH = "titles and neighbors"


TOPICS = ("breast", "biliary", "gastric", "voi")
EXCLUSION = "Exclude direct links and earlier joint citations."


@dataclass(frozen=True)
class History:
    topic: str
    cutoff: int
    since: int
    minimum: int

    def __post_init__(self):
        if self.topic not in TOPICS:
            raise ValueError(f"Unknown title screen {self.topic!r}")
        if not 1980 <= self.since <= self.cutoff <= 9999:
            raise ValueError("Candidate years must fall between 1980 and the history cutoff")
        if self.minimum < 1:
            raise ValueError("Require a positive number of historical citations")


@dataclass(frozen=True)
class Search:
    history: History
    ranking: Ranking
    budget: int
    disjoint: bool = False

    def __post_init__(self):
        if self.budget < 1:
            raise ValueError("The pair budget must be positive")


@dataclass(frozen=True)
class Plan:
    search: Search
    through: int | None = None

    def __post_init__(self):
        if self.through is not None and self.through <= self.search.history.cutoff:
            raise ValueError("The observation period must follow the search cutoff")

    def english(self):
        s = self.search
        h = s.history
        reuse = " without reusing papers" if s.disjoint else ""
        unit = "citation" if h.minimum == 1 else "citations"
        kind = "pair" if s.budget == 1 else "pairs"
        lines = [
            f"Use {h.topic} papers through {h.cutoff}.",
            f"Consider papers since {h.since} with at least {h.minimum} {unit} each.",
            EXCLUSION,
            f"Rank by {s.ranking}.",
            f"Keep {s.budget} {kind}{reuse}.",
        ]
        if self.through is None:
            lines.append("Report candidate pairs.")
        else:
            lines += [
                f"Check joint citations from {h.cutoff + 1} through {self.through}.",
                "Report observed links.",
            ]
        return "\n".join(lines) + "\n"


def compile_plan(text: str) -> Plan:
    """Reject ambiguity, unsupported claims and attempts to use future observations."""
    lines = text.strip().splitlines()
    if len(lines) not in (6, 7):
        raise ValueError("Expected five search instructions, an optional check and one report")

    def read(line, pattern, expected):
        result = re.fullmatch(pattern, lines[line - 1])
        if not result:
            raise ValueError(f"Line {line} requires {expected}")
        return result.groups()

    topic, cutoff = read(1, r"Use ([a-z]+) papers through ([0-9]{4})\.", "a screen and cutoff")
    since, count = read(
        2,
        r"Consider papers since ([0-9]{4}) with at least ([0-9]+) citations? each\.",
        "a first year and minimum citation count",
    )
    history = History(topic, int(cutoff), int(since), int(count))
    read(3, re.escape(EXCLUSION), "the direct and earlier joint citation exclusions")
    (method,) = read(4, r"Rank by ([a-z ]+)\.", "one historical ranking")
    if method not in Ranking:
        raise ValueError(f"Line 4 allows only historical scores from {', '.join(Ranking)}")
    budget, reuse = read(5, r"Keep ([0-9]+) pairs?( without reusing papers)?\.", "a pair budget")
    search = Search(history, Ranking(method), int(budget), bool(reuse))
    if len(lines) == 6:
        read(6, r"Report candidate pairs\.", "a candidate report because there is no later check")
        return Plan(search)
    start, end = read(
        6, r"Check joint citations from ([0-9]{4}) through ([0-9]{4})\.", "a later interval"
    )
    if int(start) != history.cutoff + 1:
        raise ValueError("Line 6 must start in the year immediately after the cutoff")
    read(7, r"Report observed links\.", "observed links only. Novelty and cause are unverified")
    return Plan(search, int(end))
