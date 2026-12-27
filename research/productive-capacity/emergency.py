"""Calendar-day scenarios. One post-day is 40/7 standard hours of accepted work.
All scenario choices are hypothetical. Intervals include the start and exclude the end.
"""

from collections import Counter
from dataclasses import dataclass, replace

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
    stay_days: int = HORIZON  # measured from graduation, including time on call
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
    """Reserve consecutive classes. A final class must finish before the deadline."""
    if (
        type(wait) is not int
        or wait < 0
        or (limit is not None and (type(limit) is not int or limit < 0))
    ):
        raise ValueError("Invalid wait or class count")
    remaining = p.volunteers
    for i, start in enumerate(range(p.first_training + wait, HORIZON, p.training_days)):
        finish = start + p.training_days
        if finish >= HORIZON or remaining == 0 or not p.seats or i == limit:
            return
        admitted = min(p.seats, remaining)
        accepted = admitted * p.pass_pct // 100
        remaining -= admitted
        yield start, finish, max(finish, p.opening), admitted, accepted


def result(p, wait=0, limit=None):
    """Integrate changes in available labor and food-service absence separately."""
    work = Counter({0: 0, 30: 0, 60: 0, 90: 0, HORIZON: 0})
    absence = Counter()
    offered = graduates = 0
    for start, finish, live, n, accepted in batches(p, wait, limit):
        offered += n
        graduates += accepted
        leave = min(HORIZON, finish + p.stay_days)
        absence[start] += n
        absence[finish] -= n - accepted
        absence[leave] -= accepted
        # Only time after release of the line can improve speed.
        if live < leave:
            rate = accepted * p.hours * p.novice_pct
            work[live] += rate
            if live + p.ramp_days < leave:
                gain = accepted * p.hours * (p.skilled_pct - p.novice_pct)
                work[live + p.ramp_days] += gain
                rate += gain
            work[leave] -= rate

    capacity = staff = away = absent = peak = rate = 0
    first = half = full = None
    totals = {}
    previous = 0
    for day in sorted(work.keys() | absence.keys()):
        capacity += rate * (day - previous)
        away += absent * (day - previous)
        if day in (30, 60, 90):
            totals[str(day)] = capacity / SCALE
        if day == HORIZON:
            break
        staff += work[day]
        absent += absence[day]
        peak = max(peak, absent)
        rate = min(staff, p.capacity)
        if rate > 0:
            if first is None:
                first = day
            if half is None and 2 * rate >= p.stations * SCALE:
                half = day
            if full is None and rate == p.capacity:
                full = day
        previous = day
    return {
        "offered": offered,
        "graduates": graduates,
        "first_elapsed": first,
        "half_stations_elapsed": half,
        "full_elapsed": full,
        "last_rate": rate / SCALE,
        "post_days_by": totals,
        "post_days": capacity / SCALE,
        "prior_hours_displaced": round(away * p.prior_hours / 7, 3),
        "peak_prior_weekly_hours": peak * p.prior_hours,
    }


def policies(p):
    """All distinct start/count choices, including doing nothing exactly once."""
    yield 0, 0
    for wait in range(HORIZON):
        for count, _ in enumerate(batches(p, wait), 1):
            yield wait, count


def best(p):
    """With dates known, maximize accepted work, breaking ties on prior hours."""
    possibilities = ((result(p, w, k), w, k) for w, k in policies(p))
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
        "six_classes": replace(default, volunteers=600),
        "partial_seventh": replace(default, volunteers=644),
        "on_site_only": replace(default, first_training=30),
        "training_90": replace(default, training_days=90),
        "full_time": replace(default, hours=40),
        "ten_trainers": replace(default, trainers=10),
        "twice_trainers": replace(default, trainers=40),
        "twice_volunteers": replace(default, volunteers=2000),
        "no_volunteers": replace(default, volunteers=0),
        "few_volunteers": replace(default, volunteers=200),
        "all_pass": replace(default, volunteers=200, pass_pct=100),
        "none_pass": replace(default, volunteers=200, pass_pct=0),
        "short_stay": replace(default, stay_days=42),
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
    """One fixed admission rule across opening dates. Compare waiting for evidence."""
    dates = [30, 90, 150, 181]
    worlds = [Plan(tooling=d) for d in dates]
    options = list(policies(worlds[0]))
    rush = options.index((0, max(k for _, k in options)))
    table = [[result(p, *policy) for p in worlds] for policy in options]
    rows = []
    for price in [0, 10, 25, 50, 100]:
        # 700 ticks per standard hour. Prior hours here are exact multiples of 28/7.
        pay = [
            [
                round(x["post_days"] * SCALE) - round(x["prior_hours_displaced"] * 7) * price
                for x in row
            ]
            for row in table
        ]
        maxima = list(map(max, zip(*pay, strict=True)))
        regrets = [max(a - b for a, b in zip(maxima, row, strict=True)) for row in pay]
        i = min(range(len(options)), key=lambda j: (regrets[j], options[j][1], options[j][0]))
        # An alternative: recruit only after observed opening, then optimize with
        # the remaining time. Include the empty plan even if the line never opens.
        after = [
            max(
                (row[j], -k, -w)
                for (w, k), row in zip(options, pay, strict=True)
                if not k or w >= d
            )
            for j, d in enumerate(dates)
        ]
        rows.append(
            {
                "relative_food_hour": price / 100,
                "wait": options[i][0],
                "classes": options[i][1],
                "worst_regret_hours": round(regrets[i] / 700, 3),
                "rush_worst_regret_hours": round(regrets[rush] / 700, 3),
                "payoffs_in_hours": [round(x / 700, 3) for x in pay[i]],
                "known_best_hours": [round(x / 700, 3) for x in maxima],
                "after_opening_classes": [-k for _, k, _ in after],
                "after_opening_worst_regret_hours": round(
                    max(a - b[0] for a, b in zip(maxima, after, strict=True)) / 700, 3
                ),
            }
        )
    return {"elapsed_opening": dates, "policies": len(options), "minimax": rows}
