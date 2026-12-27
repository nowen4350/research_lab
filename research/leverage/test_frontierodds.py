import json

import pytest

from research.leverage.frontierodds import RECORD, SOURCES, check, compare_point, latest, read


def test_prior_snapshot():
    assert check(read(RECORD), read(SOURCES)) == [0, -0.8, -0.3]


@pytest.mark.parametrize(
    ("group", "index", "change"),
    [
        ("crowd", 0, {"at": "2026-12-27T22:00:00Z"}),
        ("crowd", 1, {"before": "2031-01-01T05:00:00Z"}),
        ("crowd", 2, {"p": 0.25}),
        ("polymarket", 0, {"event": "main"}),
        ("polymarket", 1, {"bid": 0.11}),
        ("manifold", 3, {"event": "main"}),
        ("manifold", 0, {"bettors": 0}),
    ],
)
def test_reject_changed_record(group, index, change):
    record = read(RECORD)
    record[group][index].update(change)
    with pytest.raises(ValueError):
        check(record, read(SOURCES))


@pytest.mark.parametrize("frontier", ["nano", "labor", "biped"])
def test_no_proxy_estimates(frontier):
    record = read(RECORD)
    record["comparable_probabilities"][frontier] = 0.1
    with pytest.raises(ValueError, match="Unsupported"):
        check(record, read(SOURCES))


def test_missing_records():
    ledger = read(SOURCES)
    del ledger["documents"]["swift"]
    with pytest.raises(ValueError, match="Sources"):
        check(read(RECORD), ledger)
    record = read(RECORD)
    record["crowd"].clear()
    with pytest.raises(ValueError, match="horizon"):
        check(record, read(SOURCES))


def test_keep_long_horizons_and_tasks_separate():
    record = read(RECORD)
    record["taiwan_candidates"]["comparable_crowd_ids"]["main"][1] = 10880
    with pytest.raises(ValueError, match="Taiwan horizon"):
        check(record, read(SOURCES))
    record = read(RECORD)
    record["survey"]["cdf_by_year"]["2035"] = 0.1
    with pytest.raises(ValueError, match="Survey horizons"):
        check(record, read(SOURCES))
    record = read(RECORD)
    record["conflict"]["before_year"] = 2028
    with pytest.raises(ValueError, match="Conflict horizon"):
        check(record, read(SOURCES))


def test_embed_post_and_question(tmp_path):
    path = tmp_path / "sample.html"
    point = {"centers": [0.42]}
    obj = {"id": 10, "status": "open", "aggregations": {"recency_weighted": {"latest": point}}}
    raw = json.dumps(obj, separators=(",", ":"))
    path.write_text('{"id":10,"question":' + raw + "}")
    assert latest(path, 10)[1] == point
    path.write_text(raw * 2)
    with pytest.raises(ValueError, match="one embedded"):
        latest(path, 10)


@pytest.mark.parametrize("field", ["centers", "forecaster_count", "start_time"])
def test_crowd_reconstruction_rejects_drift(field):
    row = {"p": 0.4, "n": 9, "at": "2026-01-01T00:00:00Z"}
    point = {"centers": [0.4], "forecaster_count": 9, "start_time": 1767225600}
    compare_point(point, row)
    point[field] = 0
    with pytest.raises(ValueError, match="Crowd snapshot"):
        compare_point(point, row)
