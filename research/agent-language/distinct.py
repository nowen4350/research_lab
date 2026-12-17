"""Bounds on distinct people from three aggregate reports. All overlap counts are inclusive."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Counts:
    a: int
    b: int
    c: int
    ab: int
    ac: int
    bc: int
    abc: int | None = None

    @classmethod
    def parse(cls, text):
        """Give the number or require another observation. Never assume zero overlap."""
        lines = text.strip().splitlines()
        if len(lines) not in (7, 8) or lines[-1] != "Count distinct people.":
            raise ValueError("Expected three reports, their overlaps and a distinct count request")
        prefixes = [
            "Report A counts",
            "Report B counts",
            "Report C counts",
            "Reports A and B share",
            "Reports A and C share",
            "Reports B and C share",
        ]
        if len(lines) == 8:
            prefixes.append("All three reports share")
        counts = []
        for prefix, line in zip(prefixes, lines[:-1], strict=True):
            match = re.fullmatch(prefix + r" ([0-9]+) (?:person|people)\.", line)
            if not match:
                raise ValueError(f"Expected a count after '{prefix}'")
            counts.append(int(match[1]))
        return cls(*counts)

    def witness(self, t):
        """One possible assignment to the seven disjoint regions of a Venn diagram."""
        return {
            "A only": self.a - self.ab - self.ac + t,
            "B only": self.b - self.ab - self.bc + t,
            "C only": self.c - self.ac - self.bc + t,
            "AB only": self.ab - t,
            "AC only": self.ac - t,
            "BC only": self.bc - t,
            "ABC": t,
        }

    def solve(self, claim=None):
        # Nonnegative single-only regions give lower bounds on t. Pair-only regions
        # give upper bounds. Each integer t in the interval constructs a feasible world.
        low = max(
            0, self.ab + self.ac - self.a, self.ab + self.bc - self.b, self.ac + self.bc - self.c
        )
        high = min(self.ab, self.ac, self.bc)
        if self.abc is not None:
            low, high = max(low, self.abc), min(high, self.abc)
        if low > high:
            raise ValueError("No population satisfies these counts")
        examples = [self.witness(t) for t in sorted({low, high})]
        minimum, maximum = sum(examples[0].values()), sum(examples[-1].values())
        answer = {"minimum": minimum, "maximum": maximum, "witnesses": examples}
        if minimum != maximum:
            answer["question"] = "How many people appear in all three reports?"
        if claim is not None:
            match = re.fullmatch(r"There are exactly ([0-9]+) distinct people\.", claim.strip())
            if not match:
                raise ValueError("Expected an exact count claim")
            n = int(match[1])
            if not minimum <= n <= maximum:
                raise ValueError(
                    f"That count is impossible. Permitted range is {minimum} to {maximum}"
                )
            if minimum != maximum:
                raise ValueError(
                    f"That count is possible but unproven. Range is {minimum} to {maximum}"
                )
            answer["verified"] = claim.strip()
        return answer
