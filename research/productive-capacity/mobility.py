"""Main-job snapshots before and after three months in the US basic monthly CPS.

No person records are written. First and returning panels stay separate.
"""

from collections import Counter
from dataclasses import dataclass
from zipfile import ZipFile

MONTH = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
FIRST = 12 * 2022
LAST = 12 * 2026 + 10
HOLE = 12 * 2025 + 9
PERIODS = [i for i in range(FIRST, LAST + 1) if i != HOLE]
STEPS = (1, 3)


def filename(i):
    y, m = divmod(i, 12)
    return f"{MONTH[m]}{y % 100:02d}pub.zip"


@dataclass(frozen=True, slots=True)
class Person:
    # CPS public dictionary, 1-based inclusive positions in the basic monthly files.
    age: int
    sex_race: bytes
    mis: int
    employed: bool
    code: int
    occupation: int
    manufacturing: bool
    food: bool
    industry: int
    allocated: bool
    new_employer: bool
    hours: int

    def agrees(self, later, step):
        return (
            later.mis == self.mis + step
            and later.sex_race == self.sex_race
            and self.age <= later.age <= self.age + 1
        )


def month(path, i):
    y, m = divmod(i, 12)
    result = {}
    total = counter = 0
    with ZipFile(path) as data:
        if len(data.namelist()) != 1:
            raise ValueError("Check CPS archive")
        with data.open(data.namelist()[0]) as f:
            for row in f:
                total += 1
                if (
                    len(row.rstrip(b"\r\n")) != 1000
                    or int(row[15:17]) != m + 1
                    or int(row[17:21]) != y
                ):
                    raise ValueError("Wrong CPS layout or month")
                if int(row[160:162]) != 2 or not 18 <= int(row[121:123]) <= 65:
                    continue
                mis = int(row[62:64])
                key = row[0:15] + row[70:75] + row[146:148]
                if key in result or not 1 <= mis <= 8 or int(row[146:148]) <= 0:
                    raise ValueError("Ambiguous person key or panel")
                employed = int(row[179:181]) in (1, 2)
                code = int(row[859:863])
                occupation = int(row[475:477])
                if employed and code in (4050, 4060):
                    raise ValueError("Revisit split fast food codes")
                if employed and code == 4055:
                    counter += 1
                industry = int(row[855:859])
                factory = int(row[481:483]) == 4
                food = int(row[471:473]) == 14
                if employed and (
                    (factory != (1070 <= industry <= 3990))
                    or (occupation == 21) != (7700 <= code <= 8990)
                    or (code == 4055 and occupation != 13)
                    or (food and not factory)
                ):
                    raise ValueError("Unexpected industry or occupation correspondence")
                result[key] = Person(
                    int(row[121:123]),
                    row[128:130] + row[138:140],
                    mis,
                    employed,
                    code,
                    occupation,
                    factory,
                    food,
                    industry,
                    bool(int(row[766:768]) or int(row[768:770])),
                    int(row[425:427]) == 2,
                    int(row[217:219]),
                )
    if not 50000 < total < 300000 or not result or counter == 0:
        raise ValueError("CPS month incomplete")
    return total, result, counter


def origins(p):
    if p.mis not in (1, 5) or not p.employed or p.manufacturing or p.age >= 65:
        return ()
    if p.code == 4055:
        return ("counter", "counter_restaurant") if p.industry == 8680 else ("counter",)
    if p.occupation == 13:
        return ("other_food_service",)
    if p.occupation == 16:
        return ("sales",)
    if p.occupation == 22:
        return ("transport",)
    return ()


def follow(acc, start, end, year, step):
    for k, p in start.items():
        groups = origins(p)
        if not groups:
            continue
        q = end.get(k)
        for group in groups:
            dst = acc.setdefault(f"{p.mis}:{group}", Counter())
            dst["eligible"] += 1
            if 1 <= p.hours <= 99:
                dst["reported_hours"] += 1
                dst["total_hours"] += p.hours
                dst["under_35_hours"] += int(p.hours < 35)
            if q is None:
                continue
            dst["same_key"] += 1
            if not p.agrees(q, step):
                continue
            dst["matched"] += 1
            dst["unallocated"] += int(not (p.allocated or q.allocated))
            dst["age25plus"] += int(p.age >= 25)
            dst["early"] += int(year <= 2023)
            if not q.employed:
                continue
            dst["employed"] += 1
            dst["same_occupation"] += int(p.code == q.code)
            dst["production"] += int(q.occupation == 21)
            if not q.manufacturing:
                continue
            dst["manufacturing"] += 1
            dst["production_in_manufacturing"] += int(q.occupation == 21)
            dst["unallocated_manufacturing"] += int(not (p.allocated or q.allocated))
            dst["unallocated_both"] += int(not (p.allocated or q.allocated) and q.occupation == 21)
            dst["manufacturing_age25plus"] += int(p.age >= 25)
            dst["manufacturing_early"] += int(year <= 2023)
            dst["food_manufacturing"] += int(q.food)
            if step == 1:
                # The last-month employer question cannot confirm a three-month change.
                dst["changed_employer"] += int(q.new_employer)
                dst["changed_both"] += int(q.new_employer and q.occupation == 21)


def transitions(root, periods=PERIODS):
    if list(periods) != sorted(set(periods)):
        raise ValueError("Months must increase without duplicates")
    cache = {}
    stats = {s: {} for s in STEPS}
    pairs = Counter()
    seen = months = 0
    counts = []
    for t in periods:
        count, batch, counter = month(root / filename(t), t)
        counts.append(counter)
        seen += count
        months += 1
        cache[t] = batch
        for step in STEPS:
            if not all(t - s in cache for s in range(step + 1)):
                continue
            pairs[str(step)] += 1
            follow(stats[step], cache[t - step], batch, (t - step) // 12, step)
        cache.pop(t - max(STEPS), None)
    if not all(
        len(s) == 10 and all(0 < d["matched"] <= d["eligible"] for d in s.values())
        for s in stats.values()
    ):
        raise ValueError("Need nonempty matched samples")
    return {
        "months": months,
        "records": seen,
        "range_counter_records_18_65": [min(counts), max(counts)],
        "complete_windows": dict(pairs),
        "counts": {str(s): a for s, a in stats.items()},
    }
