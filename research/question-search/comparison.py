"""Paired comparisons of ranked lists, allowing arbitrary missing relevance labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    success: bool
    unknown: frozenset[int]

    @property
    def possible(self):
        return self.success or bool(self.unknown)


def outcome(ids, grades, threshold=2):
    return Outcome(
        any(grades.get(i, -1) >= threshold for i in ids),
        frozenset(i for i in ids if grades.get(i, -1) < 0),
    )


def upper(new, old):
    """Largest possible new minus old success on this case, with binary utilities."""
    if old.success:
        return int(new.possible) - 1
    # To win, a new hit has to be outside the unknowns that would also help old.
    return int(new.success or bool(new.unknown - old.unknown))


def influential(old, new, grades, threshold=2):
    """Which unknowns can change the difference for some completion of the others?"""

    def needed(ids):
        result = outcome(ids, grades, threshold)
        return frozenset() if result.success else result.unknown

    a, b = needed(old), needed(new)
    # The same unresolved OR on both sides cancels. Otherwise even a shared
    # paper can be decisive if an exclusive paper resolves just one side.
    return a | b if a != b else frozenset()


def compare(pairs, threshold=2):
    """Pairs contain old and new paper IDs plus this case's judgments."""
    if not pairs:
        raise ValueError("No cases to compare")
    wins = losses = low = high = same = 0
    for old, new, grades in pairs:
        a, b = outcome(old, grades, threshold), outcome(new, grades, threshold)
        wins += b.success and not a.success
        losses += a.success and not b.success
        same += set(old) == set(new)
        low -= upper(a, b)
        high += upper(b, a)
    return dict(
        wins=wins,
        losses=losses,
        ties=len(pairs) - wins - losses,
        net=wins - losses,
        possible_net=[low, high],
        same_set=same,
    )


def summarize(rows, threshold=2):
    """Each row contains one reading list and that case's judgment map."""
    if not rows or any(not ids for ids, _ in rows):
        raise ValueError("Need at least one case and one read per case")
    outcomes = [outcome(ids, grades, threshold) for ids, grades in rows]
    total = sum(len(ids) for ids, _ in rows)
    return dict(
        hits=sum(o.success for o in outcomes),
        possible_hits=sum(o.possible for o in outcomes),
        slots=total,
        judged_slots=total - sum(len(o.unknown) for o in outcomes),
    )
