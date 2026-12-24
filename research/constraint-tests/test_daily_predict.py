from datetime import datetime
from itertools import product

import pytest
from daily_inputs import arrivals, gpu_seconds, month
from daily_predict import ONE, RATES, averaged, choose, normalize, replay, scale, summarize


def test_day_and_deadlines():
    submit = datetime(2017, 8, 14)
    cut = datetime(2017, 11, 6)
    row = {
        "start_time": "2017-08-14 01:00:00",
        "end_time": "2017-08-14 02:00:00",
        "detail": [{"gpus": [1, 2]}, {"gpus": [3]}],
    }
    job = {"submitted_time": submit.isoformat(), "status": "Pass", "attempts": [{}, row]}
    future = {"submitted_time": "2017-11-06 00:00:00"}
    r = arrivals([job, future], "train")
    assert sum(r["seconds"]) == r["seconds"][0] == 10800
    assert r["counts"] == {"used": 1}
    assert gpu_seconds({**job, "status": "Killed"}, submit, cut)[0] == "not_passed"
    assert gpu_seconds({**job, "attempts": []}, submit, cut)[0] == "no_attempt"
    row["detail"] = []
    assert gpu_seconds(job, submit, cut)[0] == "missing_units"
    row["end_time"] = cut.isoformat()
    assert gpu_seconds(job, submit, cut)[0] == "late"
    row["end_time"] = row["start_time"]
    assert gpu_seconds(job, submit, cut)[0] == "invalid_time"
    row["end_time"] = None
    assert gpu_seconds(job, submit, cut)[0] == "missing_time"
    assert [month(y).day for y in range(2023, 2027)] == [6, 4, 3, 2]
    with pytest.raises(ValueError):
        normalize({"part": "test"})


def test_daily_peak_and_loss():
    assert scale(1, [5, 2]) == 3
    assert scale(1, [2, 5]) == 0
    assert summarize([(x, x) for x in range(1, 11)]) == [55, 10, 9]
    assert choose([[6 * (RATES[-1] - p), 1, 0] for p in RATES]) == 0
    # Energy cannot clear a job released after a pulse with an empty store and no battery.
    assert replay([0] * 23 + [ONE], [ONE] + [0] * 23, ONE, 0) == (ONE, ONE)
    assert replay([0] * 23 + [ONE], [ONE] + [0] * 23, ONE) == (0, 0)
    with pytest.raises(ValueError):
        replay([1], [1], 1)


def test_averaging_gap():
    a = [[0] * 24, [ONE] * 24]
    g = [[ONE] * 24, [0] * 24]
    assert averaged(a, g, ONE) == [0, 4, 0]
    assert summarize([replay(x, y, ONE) for x, y in product(a, g)]) == [24 * ONE, 4, 24 * ONE]
    checks = 0
    for x, y, u, v in product(range(3), repeat=4):
        a = [[x * ONE] * 24, [y * ONE] * 24]
        g = [[u * ONE] * 24, [v * ONE] * 24]
        for p in RATES:
            end, n, peak = averaged(a, g, p)
            cases = [replay(j, h, p) for j, h in product(a, g)]
            assert n == 4 and end <= sum(t for t, _ in cases) and peak <= sum(k for _, k in cases)
            checks += 1
    assert checks == 324
