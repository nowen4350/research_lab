"""One serial path, with repeat attempts after rejected deliveries. Hours."""

from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Route:
    queue: int
    make: int
    transit: int
    inspect: int
    feedback: int
    reject: F

    def __post_init__(self):
        if min(self.queue, self.make, self.transit, self.inspect, self.feedback) < 0:
            raise ValueError("Negative time")
        if not 0 <= self.reject < 1:
            raise ValueError("Expected eventual acceptance")

    def first(self):
        return self.queue + self.make + self.transit + self.inspect

    def mean(self):
        return (self.first() + self.reject * self.feedback) / (1 - self.reject)

    def late(self, deadline):
        # At most this many completed attempts fit before or at the deadline.
        if deadline < self.first():
            return F(1)
        cycle = self.first() + self.feedback
        attempts = 1 + (deadline - self.first()) // cycle if cycle else 1
        return self.reject**attempts if cycle else F(0)


def examples():
    for name, queue, transit, feedback in [
        ("near", 2, 2, 1),
        ("far", 2, 14, 1),
        ("near_busy", 16, 2, 1),
        ("far_return", 2, 14, 14),
    ]:
        yield name, Route(queue, 6, transit, 2, feedback, F(1, 5))


if __name__ == "__main__":
    for name, route in examples():
        print(name, route.first(), float(route.mean()), float(route.late(50)))
