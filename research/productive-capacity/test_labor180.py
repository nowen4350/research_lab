"""Independent daily accounting and public checks for the two distinct evidence bases."""

from dataclasses import replace
from random import Random
from zipfile import ZipFile

import emergency as e
import labor180
import mobility as m
import pytest


def daily(p, wait=0, limit=180):
    """Count each class on each of 180 dates. No event jumps or shared cohort code."""
    enrolled = passed = 0
    courses, rates, missing = [], [], []
    cap = 4000 * min(p.stations, p.tests, p.materials)
    for day in range(180):
        since = day - p.first_training - wait
        if (
            since >= 0
            and since % p.training_days == 0
            and day + p.training_days < 180
            and len(courses) < limit
            and enrolled < p.volunteers
            and p.trainers * p.per_trainer
        ):
            n = min(p.volunteers - enrolled, p.trainers * p.per_trainer)
            courses.append((day + p.training_days, n, n * p.pass_pct // 100))
            enrolled += n
        labor = absent = 0
        for finish, n, qualified in courses:
            if day == finish:
                passed += qualified
            if day < finish:
                absent += n
            elif day - finish < p.stay_days:
                absent += qualified
                active = day - max(finish, p.tooling, p.inspection, p.supply)
                if active >= 0:
                    pct = p.novice_pct if active < p.ramp_days else p.skilled_pct
                    labor += qualified * pct * p.hours
        rates.append(min(labor, cap))
        missing.append(absent * p.prior_hours)

    return {
        "offered": enrolled,
        "graduates": passed,
        "first_elapsed": next((d for d, x in enumerate(rates) if x), None),
        "half_stations_elapsed": next(
            (d for d, x in enumerate(rates) if x and x >= 2000 * p.stations), None
        ),
        "full_elapsed": next((d for d, x in enumerate(rates) if x and x == cap), None),
        "post_days_by": {str(d): sum(rates[:d]) / 4000 for d in (30, 60, 90)},
        "post_days": sum(rates) / 4000,
        "last_rate": rates[-1] / 4000,
        "prior_hours_displaced": round(sum(missing) / 7, 3),
        "peak_prior_weekly_hours": max(missing),
    }


def test_daily_oracle():
    scenarios = e.standard()
    assert len(scenarios) == 25
    for row in scenarios.values():
        p, s = e.Plan(**row["plan"]), row["schedule"]
        assert daily(p) == row["rush"]
        assert s == {
            "wait": s["wait"],
            "classes": s["classes"],
            **daily(p, s["wait"], s["classes"]),
        }
        assert s["post_days"] == row["rush"]["post_days"]
        assert s["prior_hours_displaced"] <= row["rush"]["prior_hours_displaced"]
    rng = Random(180)
    for _ in range(250):
        p = e.Plan(
            volunteers=rng.randrange(1001),
            training_days=rng.randrange(1, 61),
            first_training=rng.randrange(30),
            stay_days=rng.randrange(181),
            pass_pct=rng.randrange(101),
            ramp_days=rng.randrange(40),
            tooling=rng.randrange(191),
            tests=rng.randrange(301),
            prior_hours=rng.randrange(41),
        )
        wait, k = rng.randrange(60), rng.randrange(10)
        assert daily(p, wait, k) == e.result(p, wait, k)


def test_clock_food_and_ceiling():
    p = e.Plan()
    assert e.result(p)["first_elapsed"] == 30
    assert e.result(p, 30)["first_elapsed"] == 51
    assert e.result(replace(p, training_days=179))["post_days"] == 33.6
    assert e.result(replace(p, training_days=180))["offered"] == 0
    assert e.result(p, limit=1)["prior_hours_displaced"] == (100 * 21 + 80 * 159) * 4
    assert e.result(p, limit=1)["peak_prior_weekly_hours"] == 2800
    assert e.result(p)["full_elapsed"] == 147
    assert e.best(p)["classes"] == 7
    six = e.result(p, limit=6)
    assert six["full_elapsed"] == 154 and six["post_days"] == 28867.2
    assert e.result(replace(p, volunteers=643))["post_days"] < 28968
    partial = e.result(replace(p, volunteers=644))
    assert partial["post_days"] == e.result(p)["post_days"] == 28968
    assert partial["prior_hours_displaced"] == 263196
    assert e.result(replace(p, volunteers=0)) == e.result(p, limit=0)
    for blocked in (
        replace(p, tooling=180),
        replace(p, tests=0),
        replace(p, trainers=0),
        replace(p, stay_days=0),
    ):
        assert e.result(blocked)["first_elapsed"] is None
        assert e.best(blocked)["classes"] == 0
    for kwargs in ({"training_days": 0}, {"pass_pct": 101}, {"novice_pct": 91}, {"stay_days": -1}):
        with pytest.raises(ValueError):
            e.Plan(**kwargs)


def test_materials_and_additional():
    saved = labor180.read(labor180.SAVED)["scenarios"]
    p = e.Plan(**saved["limited_input"]["plan"])
    assert (p.stations, p.materials, p.tests) == (300, 80, 300)
    # At elapsed 58 the first class improves. The second remains at novice speed.
    assert 80 * 28 * (90 + 60) >= 80 * 4000 > 2 * 80 * 28 * 60
    assert e.result(p)["full_elapsed"] == 58
    more = replace(p, trainers=40)
    assert e.result(more)["full_elapsed"] == 42
    assert e.result(more)["post_days"] - e.result(p)["post_days"] == 608
    for workers in (0, 33, 79, 80, 81, 300):
        for extra in (0, 1, 100):
            gain = min(workers + extra, 80) - min(workers, 80)
            assert gain == min(extra, max(0, 80 - workers))


def test_selection_at_the_same_offer():
    def net_hours(pct):
        row = e.result(e.Plan(volunteers=200, pass_pct=pct))
        return row["post_days"] * 40 / 7 - row["prior_hours_displaced"] / 4

    assert net_hours(0) == -4200
    assert net_hours(80) == 49608
    assert net_hours(100) == 63060


def test_uncertain_opening_with_independent_calendar():
    table = e.tradeoff()
    choices = [(0, 0)] + [(w, k) for k in range(1, 9) for w in range(180 - 21 * k)]
    assert len(choices) == table["policies"] == 685
    assert set(choices) == set(e.policies(e.Plan()))
    dates = table["elapsed_opening"]
    assert dates == [30, 90, 150, 181]
    ledgers = {a: [daily(e.Plan(tooling=d), *a) for d in dates] for a in choices}
    assert len(table["minimax"]) == 5
    for row in table["minimax"]:
        price = row["relative_food_hour"]
        pay = {
            a: [
                round(r["post_days"] * 4000 - 700 * price * r["prior_hours_displaced"])
                for r in records
            ]
            for a, records in ledgers.items()
        }
        regrets = {a: 0 for a in choices}
        after = 0
        for j, d in enumerate(dates):
            value = max(v[j] for v in pay.values())
            delayed = max(v[j] for (w, k), v in pay.items() if k == 0 or w >= d)
            after = max(after, value - delayed)
            for a, v in pay.items():
                regrets[a] = max(regrets[a], value - v[j])
        chosen = row["wait"], row["classes"]
        assert regrets[chosen] == min(regrets.values())
        assert row["worst_regret_hours"] == round(regrets[chosen] / 700, 3)
        assert row["after_opening_worst_regret_hours"] == round(after / 700, 3)
        assert row["rush_worst_regret_hours"] == round(regrets[0, 8] / 700, 3)


def test_linkage_and_roles():
    base = m.Person(64, b"0101", 1, True, 4055, 13, False, False, 8680, False, False, 28)
    q = replace(
        base,
        age=65,
        mis=2,
        code=7700,
        occupation=21,
        manufacturing=True,
        food=True,
        industry=1070,
        new_employer=True,
    )
    end = {
        0: q,
        1: replace(q, industry=7580, manufacturing=False, food=False),
        2: replace(q, allocated=True),
        3: replace(q, age=63),
        4: replace(q, sex_race=b"0102"),
        5: replace(q, mis=6),
        6: replace(q, employed=False),
    }
    acc = {}
    m.follow(acc, dict.fromkeys(range(8), base), end, 2022, 1)
    r = acc["1:counter"]
    assert r == acc["1:counter_8680"]
    assert (r["eligible"], r["same_key"], r["matched"], r["employed"]) == (8, 7, 4, 3)
    assert r["production"] == 3 and r["production_in_services_7580"] == 1
    assert r["changed_both"] == r["manufacturing"] == 2
    assert r["unallocated_both"] == 1 and r["unallocated"] == 3
    assert not m.origins(replace(base, age=65))
    assert not m.origins(replace(base, manufacturing=True))
    assert not m.origins(replace(base, mis=2))


def test_split_codes_and_calendar(tmp_path):
    assert m.filename(m.FIRST) == "jan22pub.zip" and m.filename(m.LAST) == "nov26pub.zip"
    assert len(m.PERIODS) == 58 and m.HOLE not in m.PERIODS
    for split in (b"4050", b"4060"):
        a = bytearray(b"0" * 1000)
        a[15:21] = b"012022"
        a[859:863] = split
        with ZipFile(tmp_path / "synthetic.zip", "w") as z:
            z.writestr("example", a)
        with pytest.raises(ValueError, match="split"):
            m.month(tmp_path / "synthetic.zip", m.FIRST)
    with pytest.raises(ValueError, match="duplicates"):
        m.transitions(tmp_path, [m.FIRST] * 2)


def test_saved_evidence():
    saved = labor180.read(labor180.SAVED)
    labor180.check_evidence(saved)
    assert saved["training"]["51-2092.00"]["OJ"] == [14.52, 44.2, 69.61]
    assert saved["training"]["53-7064.00"]["OJ"] == [48.52, 80.79, 96.39]
    assert saved["demonstration"]["53-7064.00"]["pct"] == 23.99
    m1 = saved["mobility"]["counts"]["1"]
    assert m1["1:counter"]["manufacturing"] == 0
    returning = m1["5:counter"]
    assert returning["manufacturing"] == 5
    assert returning["unallocated_manufacturing"] == returning["changed_employer"] == 0
    m3 = saved["mobility"]["counts"]["3"]
    for panel, expected in [("1", (1122, 850, 5, 2)), ("5", (1180, 927, 8, 5))]:
        r = m3[panel + ":counter"]
        assert (
            r["eligible"],
            r["matched"],
            r["manufacturing"],
            r["production_in_manufacturing"],
        ) == expected
        assert r["manufacturing_twice"] == 3
    assert m3["1:counter"]["production_in_services_7580"] == 1
    assert m3["1:counter"]["total_hours"] / m3["1:counter"]["reported_hours"] == 28.3
    m3["1:counter"]["production_in_manufacturing"] += 20
    with pytest.raises(ValueError, match="Invalid CPS"):
        labor180.check_evidence(saved)
