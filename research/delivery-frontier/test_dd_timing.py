import copy
import random
import sys
from datetime import date, timedelta
from itertools import product

import dd_timing as t
import pytest


def schedules(design, part, slots, cap):
    """Every attainable total. Managers may idle in any period."""
    states = {0}
    ready = [0, 0]
    for a, s, c in zip(design, part, slots, strict=True):
        ready = [ready[0] + a, ready[1] + s]
        states = {d + x for d in states for x in range(c + 1) if d + x <= min(*ready, cap)}
    return states


def test_formula_against_every_schedule():
    calendars = list(product(range(3), repeat=3))
    checked = 0
    for design, part, slots in product(calendars, repeat=3):
        cap = (sum(design) + sum(slots)) % 5
        best = t.accepted(design, part, slots, cap)
        assert schedules(design, part, slots, cap) == set(range(best + 1))
        checked += 1
    assert checked == 27**3


def test_same_output_loss_hides_opposite_answers():
    rows = t.example()
    late, part = rows["last week of slots lost"], rows["other input two weeks late"]
    assert rows["normal"]["old"] == 10
    assert late["old"] == part["old"] == 7
    assert (late["release"], part["release"]) == (10, 7)
    assert late["fee"] == part["fee"] == 7
    assert late["both"] == 14


def test_one_choice_before_the_state_is_known():
    """Compare the date test with every pair of states on small calendars."""
    jobs = [x for x in product(range(3), repeat=2) if sum(x) == 2]
    slots = list(product(range(3), repeat=2))
    seen = {"dominates": 0, "fee ahead": 0, "guarantee only": 0}
    for old, early in product(jobs, repeat=2):
        if old[0] > early[0]:
            continue
        for cap, more in ((0, 1), (0, 2), (1, 2)):
            world = []
            for part, c in product(jobs, slots):
                reach = max(schedules(old, part, c, 9))
                fee = max(schedules(old, part, c, more))
                release = max(schedules(early, part, c, cap))
                assert (release >= fee) == (reach <= cap)
                world.append((part, c, reach, {"fee": fee, "release": release}))
            for x, y in product(world, repeat=2):
                score = t.choose([x[3], y[3]], 2)
                every, some = max(x[2], y[2]) <= cap, min(x[2], y[2]) <= cap
                assert score["release"]["never_worse"] == every
                assert (score["release"]["missed"] <= score["fee"]["missed"]) == some
                seen["dominates"] += every
                seen["fee ahead"] += not some
                seen["guarantee only"] += some and not every
                milder = x[0][0] >= y[0][0] and all(p >= q for p, q in zip(x[1], y[1], strict=True))
                if milder and x[2] <= cap:
                    assert y[3]["release"] >= y[3]["fee"]
    assert min(seen.values()) > 0


def test_missing_states_and_criteria_change_the_choice():
    rows = t.choices()

    def pair(name, score):
        return rows[name]["fee"][score], rows[name]["release"][score]

    assert pair("normal or early loss", "missed") == (0, 4)
    assert rows["normal or early loss"]["fee"]["never_worse"]
    assert pair("normal or late loss", "missed") == (7, 4)
    assert pair("normal or late loss", "regret") == (3, 4)
    assert pair("normal or late loss, fee 30", "regret") == (4, 3)
    assert pair("all four", "missed") == (7, 7)
    assert rows["late loss or late part"]["release"]["never_worse"]
    with pytest.raises(ValueError):
        t.choose([], 14)


def test_sign_laws_have_cases_on_both_sides():
    counts, witness = t.laws()
    assert all(counts[x]["raised"] == 0 < counts[x]["lowered"] for x in ("fee", "input", "before"))
    assert counts["after"]["lowered"] == 0 < counts["after"]["raised"]
    assert counts["mixed"]["raised"] and counts["mixed"]["lowered"]
    for sign, w in witness.items():
        gains = [
            t.accepted(w["early"], w["part"], c, w["cap"])
            - t.accepted(w["old"], w["part"], c, w["cap"])
            for c in (w["slots"], w["left"])
        ]
        assert gains[1] > gains[0] if sign == "raised" else gains[1] < gains[0]


def simulate(design, part, slots, cap):
    """Pair the kth design with the kth part, then serve jobs one at a time."""
    ready = sorted(max(x) for x in zip(sorted(design), sorted(part), strict=True))[:cap]
    done = 0
    for period, count in enumerate(slots):
        while count and done < len(ready) and ready[done] <= period:
            done, count = done + 1, count - 1
    return done


def test_laws_on_longer_random_calendars():
    r = random.Random(1224)
    moved = dict.fromkeys(("fee", "input", "before", "after"), 0)
    for _ in range(25_000):
        n, jobs = r.randint(4, 9), r.randint(1, 9)
        old = [r.randrange(n) for _ in range(jobs)]
        early = [max(0, x - r.randint(0, 3)) for x in old]
        part = [r.randrange(n) for _ in range(jobs)]
        late = [x + r.randint(0, 4) for x in part]
        full = [r.randint(0, 4) for _ in range(n)]
        cut = [r.randint(0, x) for x in full]
        cap = r.randint(1, jobs + 2)
        more = cap + r.randint(1, 4)

        def gain(other, slots, old=old, early=early, cap=cap):
            return simulate(early, other, slots, cap) - simulate(old, other, slots, cap)

        def fee(other, slots, old=old, cap=cap, more=more):
            return simulate(old, other, slots, more) - simulate(old, other, slots, cap)

        first, last = min(old), max(old + part)
        normal = gain(part, full)
        change = {
            "fee": fee(late, cut) - fee(part, full),
            "input": gain(late, full) - normal,
            "before": gain(part, cut[:first] + full[first:]) - normal,
            "after": normal - gain(part, full[:last] + cut[last:]),
        }
        for name, value in change.items():
            assert value <= 0, name
            moved[name] += value < 0
    assert min(moved.values()) > 0


def test_strict_interval_rule():
    """Compare the four endpoint checks with every count in small boxes."""
    pairs = [(x, y) for x in range(4) for y in range(x, 4)]
    seen = {True: 0, False: 0}
    for m, big, small, window in product(pairs, repeat=4):
        every = all(
            e > 0 and x < s + e and r < s and r < x
            for x in range(m[0], m[1] + 1)
            for s in range(big[0], big[1] + 1)
            for r in range(small[0], small[1] + 1)
            for e in range(window[0], window[1] + 1)
        )
        rule = window[0] > 0 and m[1] < big[0] + window[0] and small[1] < big[0] and small[1] < m[0]
        assert every == rule
        seen[rule] += 1
    assert min(seen.values()) > 0


def test_date_bounds_are_sharp():
    day = [date(2027, 1, 1) + timedelta(i) for i in range(6)]
    pairs = [(x, y) for x in range(6) for y in range(x, 6)]
    for design, other, days in product(pairs, pairs, range(5)):
        moves = {
            max(r, s) - max(r - days, s)
            for r in range(design[0], design[1] + 1)
            for s in range(other[0], other[1] + 1)
        }
        low, high = t.shift([day[i] for i in design], [day[i] for i in other], days)
        assert moves == set(range(low, high + 1))


def test_one_dependency_changes_the_storey_answer():
    case = t.read(t.HERE / "timing.json")["cases"]["borden-storey"]
    assert t.judge(case, 90) == {"free": [0, 0], "bound": [1, 90]}
    assert t.judge(case, 365)["bound"] == [1, 183]
    everything = {**case, "may_wait_for_design": ["materials", "permit"]}
    assert t.judge(everything, 365)["bound"] == [365, 365]
    permit = copy.deepcopy(case)
    permit["inputs"]["permit"] = ["2028-01-01", "2028-01-31"]
    assert t.judge(permit, 90) == {"free": [0, 0], "bound": [0, 0]}


@pytest.mark.parametrize("fault", ["unknown", "empty", "reversed", "negative"])
def test_bad_records_fail(fault):
    case = copy.deepcopy(t.read(t.HERE / "timing.json")["cases"]["wilson"])
    days = 30
    if fault == "unknown":
        case["may_wait_for_design"] = ["missing"]
    elif fault == "empty":
        case["inputs"] = {}
    elif fault == "reversed":
        case["design"].reverse()
    else:
        days = -1
    with pytest.raises(ValueError):
        t.judge(case, days)


def test_default_run_needs_no_private_files(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["dd_timing.py"])
    t.main()
    assert "last week of slots lost: old 7, fee 7, release 10, both 14" in capsys.readouterr().out


def test_changed_source_fails(tmp_path):
    register = t.read(t.HERE / "timing.json")["sources"]
    for key in register:
        (tmp_path / f"{key}.pdf").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed input"):
        t.check(tmp_path, register)
