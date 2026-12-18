"""Check how gains on alerted jobs interact with changes to the rest of a queue."""

from collections import defaultdict
from itertools import product


def interval(n, s, m, k, x=None):
    """Possible net changes with at most k unflagged changes, with or without linkage."""
    if not (0 <= s <= n and 0 <= m <= n and k >= 0):
        raise ValueError("Invalid counts or spillover cap")
    if x is None:
        return -min(m + k, s), min(m + k, n - s)
    if not (0 <= x <= m and 0 <= s - x <= n - m):
        raise ValueError("Invalid overlap between flags and successes")
    return -x - min(k, s - x), m - x + min(k, n - m - (s - x))


def possibilities(limit):
    """Add individual binary outcomes, tracking actual flips independently of the net."""
    states = {(0, 0, 0, 0, 0)}
    units = [
        (s, m, s * m, int(not m and alt != s), alt - s) for s, m, alt in product([0, 1], repeat=3)
    ]
    for n in range(limit + 1):
        groups = defaultdict(set)
        for s, m, x, flips, d in states:
            for k in range(flips, n - m + 1):
                groups[n, s, m, k].add((x, d))
        for key, pairs in groups.items():
            yield key, sorted(pairs)
        if n < limit:
            states = {
                (s + a, m + b, x + c, flips + f, d + e)
                for s, m, x, flips, d in states
                for a, b, c, f, e in units
            }


def schedules(t, length, cap):
    """Simulate actual completion clocks at every position in the queue."""
    if not (1 <= length <= t and cap >= 0):
        raise ValueError("Invalid vehicle example")
    all_moves, saving_only = set(), set()
    for start in range(t + 1):
        clock = short = 0
        saved = False
        for i in range(t + 1):
            if i == start:
                clock += length
                saved = clock <= t
            else:
                clock += 1
                short += clock <= t
        if t - short <= cap:
            d = short + saved - t
            all_moves.add(d)
            if saved or start == t:
                saving_only.add(d)
    return sorted(all_moves), sorted(saving_only)


def compare(local, other, label):
    if (
        not local
        or other is not None
        and (len(other) != len(local) or sorted(other) != sorted(local))
    ):
        raise ValueError(f"Empty or mismatched {label} enumeration")


def verify(limit, *, spill=None, vehicle=None):
    rows, jobs = [], []
    linked = 0
    for key, pairs in possibilities(limit):
        n, s, m, k = key
        by_x = defaultdict(list)
        for x, d in pairs:
            by_x[x].append(d)
        if set(by_x) != set(range(max(0, s + m - n), min(s, m) + 1)):
            raise ValueError(f"Missing linkage case at {key}")
        for x, values in [(None, sorted({d for _, d in pairs})), *by_x.items()]:
            low, high = interval(*key, x)
            if values != list(range(low, high + 1)):
                raise ValueError(f"Wrong bound at {key}, x={x}")
        linked += len(by_x)
        rows.append([*key, [list(v) for v in pairs]])
    if len(rows) != sum((n + 1) ** 2 * (n + 2) // 2 for n in range(limit + 1)):
        raise ValueError("Incomplete spillover enumeration")
    for t in range(1, limit + 1):
        for length, cap in product(range(1, t + 1), range(t + 1)):
            all_moves, saving_only = schedules(t, length, cap)
            possible = list(range(-min(cap, length - 1), 1))
            saving = sorted({0, 1 - length}) if length <= cap else [0]
            if all_moves != possible or saving_only != saving:
                raise ValueError(f"Wrong vehicle bound at {(t, length, cap)}")
            jobs.append([t, length, cap, all_moves, saving_only])
    compare(rows, spill, "spillover")
    compare(jobs, vehicle, "vehicle")
    return len(rows), linked, len(jobs)


if __name__ == "__main__":
    print("Four jobs, three usually on time, one flagged and normally late")
    print("No other jobs can change", interval(4, 3, 1, 0, 0))
    print("All three can change", interval(4, 3, 1, 3, 0))
    moves, priority = schedules(3, 3, 3)
    print("One vehicle, any position", moves)
    print("One vehicle, move only if saved", priority)
    print("Verified counts, linked counts and queues through ten", verify(10))
