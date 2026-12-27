"""Calendar-day scenarios. One unit is the scheduled work of one qualified full-time post
for one calendar day, or 40/7 standard hours. All scenario choices are hypothetical.
"""

from dataclasses import dataclass, replace
from itertools import product

HORIZON = 180
SCALE = 40 * 100  # weekly hours times a productivity percentage per post


@dataclass(frozen=True)
class Plan:
    volunteers: int = 1000
    trainers: int = 20
    per_trainer: int = 5
    training_days: int = 21
    first_training: int = 0
    pass_pct: int = 80
    hours: int = 28
    prior_hours: int = 28
    ramp_days: int = 28
    novice_pct: int = 60
    skilled_pct: int = 90
    tooling: int = 30
    supply: int = 0
    inspection: int = 0
    stations: int = 300
    materials: int = 300
    tests: int = 300

    def __post_init__(self):
        if (
            any(type(v) is not int or v < 0 for v in vars(self).values())
            or self.training_days == 0
            or self.pass_pct > 100
            or not self.novice_pct <= self.skilled_pct <= 100
        ):
            raise ValueError("Invalid dates, rates or cohort")

    @property
    def opening(self):
        return max(self.tooling, self.supply, self.inspection)

    @property
    def capacity(self):
        return min(self.stations, self.materials, self.tests) * SCALE

    @property
    def seats(self):
        return self.trainers * self.per_trainer


def batches(p, wait=0, limit=None):
    """Admit at a constant interval. Do not start a class with no working day left."""
    if wait < 0 or (limit is not None and limit < 0):
        raise ValueError("Negative wait or class count")
    remaining = p.volunteers
    for i, start in enumerate(range(p.first_training + wait, HORIZON, p.training_days)):
        finish = start + p.training_days
        if finish >= HORIZON or remaining == 0 or not p.seats or i == limit:
            return
        admitted = min(p.seats, remaining)
        accepted = admitted * p.pass_pct // 100
        remaining -= admitted
        # Speed improves only once the line and materials are ready for work.
        live = max(finish, p.opening)
        yield start, finish, live, admitted, accepted


def result(p, wait=0, limit=None):
    """Exact step integration. Graduates stay on call. Others return after the course."""
    events = {0: 0, HORIZON: 0}
    away = offered = graduates = 0
    for _start, finish, live, n, accepted in batches(p, wait, limit):
        offered += n
        graduates += accepted
        away += n * p.training_days + accepted * (HORIZON - finish)
        for day, gain in [(live, p.novice_pct), (live + p.ramp_days, p.skilled_pct - p.novice_pct)]:
            if day < HORIZON:
                events[day] = events.get(day, 0) + accepted * gain * p.hours
    capacity = staff = 0
    first = full = None
    previous = 0
    for day, jump in sorted(events.items()):
        capacity += min(staff, p.capacity) * (day - previous)
        staff += jump
        if min(staff, p.capacity) > 0:
            if first is None:
                first = day
            if full is None and staff >= p.capacity:
                full = day
        previous = day
    return {
        "offered": offered,
        "graduates": graduates,
        "first_elapsed": first,
        "full_elapsed": full,
        "last_rate": min(staff, p.capacity) / SCALE,
        "post_days": capacity / SCALE,
        "prior_hours_displaced": round(away * p.prior_hours / 7, 3),
        "peak_prior_weekly_hours": peak_absence(p, wait, limit) * p.prior_hours,
    }


def peak_absence(p, wait, limit):
    on_call = peak = 0
    for _, _, _, admitted, accepted in batches(p, wait, limit):
        peak = max(peak, on_call + admitted)
        on_call += accepted
    return peak


def best(p):
    """Among consecutive-class policies maximize usable output, then preserve prior hours.
    Never condition this policy on a date the planner has not learned.
    """
    max_classes = len(list(batches(p)))
    possibilities = (
        (result(p, w, k), w, k) for w, k in product(range(HORIZON + 1), range(max_classes + 1))
    )
    record, w, k = max(
        possibilities,
        key=lambda item: (
            item[0]["post_days"],
            -item[0]["prior_hours_displaced"],
            -item[2],
            -item[1],
        ),
    )
    return {"wait": w, "classes": k, **record}


def standard():
    default = Plan()
    cases = {
        "ready": replace(default, tooling=0),
        "refit": default,
        "on_site_only": replace(default, first_training=30),
        "training_90": replace(default, training_days=90),
        "full_time": replace(default, hours=40),
        "ten_trainers": replace(default, trainers=10),
        "twice_trainers": replace(default, trainers=40),
        "twice_volunteers": replace(default, volunteers=2000),
        "late_tooling": replace(default, tooling=150),
        "late_material": replace(default, supply=120),
        "late_testing": replace(default, inspection=120),
        "no_facility": replace(default, tooling=181),
        "no_input": replace(default, materials=0),
        "limited_input": replace(default, materials=80),
        "limited_input_more_trainers": replace(default, materials=80, trainers=40),
        "change_both": replace(default, materials=180, trainers=40),
        "change_input": replace(default, materials=180),
        "training_space_late": replace(default, tooling=150, first_training=150),
    }
    return {
        name: {"plan": vars(p), "rush": result(p), "schedule": best(p)} for name, p in cases.items()
    }


def tradeoff():
    # The plant opening is uncertain when recruitment starts. Compare the same admission
    # rule in all states, including the consequence of an entirely unavailable plant.
    dates = (30, 90, 150, 181)
    worlds = [Plan(tooling=d) for d in dates]
    options = list(product(range(HORIZON + 1), range(len(list(batches(worlds[0]))) + 1)))
    table = [[result(p, *policy) for p in worlds] for policy in options]
    rows = []
    for price in [0, 0.1, 0.25, 0.5, 1]:
        # One standard productive factory hour has value 1. No probability weights.
        # Use 7000 ticks per hour. Starting hours are multiples of 7.
        pay = [
            [
                round(x["post_days"] * SCALE) * 10
                - round(x["prior_hours_displaced"] * price * 7000)
                for x in row
            ]
            for row in table
        ]
        maxima = list(map(max, zip(*pay, strict=True)))
        regrets = [max(a - b for a, b in zip(maxima, row, strict=True)) for row in pay]
        i = min(range(len(options)), key=lambda j: (regrets[j], options[j][1], options[j][0]))
        rows.append(
            {
                "relative_food_hour": price,
                "wait": options[i][0],
                "classes": options[i][1],
                "worst_regret_hours": round(regrets[i] / 7000, 3),
                "rush_worst_regret_hours": round(
                    regrets[options.index((0, len(list(batches(worlds[0])))))] / 7000, 3
                ),
                "payoffs_in_hours": [round(x / 7000, 3) for x in pay[i]],
            }
        )
    return {"elapsed_opening": dates, "policies": len(options), "minimax": rows}
