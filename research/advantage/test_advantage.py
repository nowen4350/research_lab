"""Adversarial fixtures for units, matches, entry, overlapping windows and revisions."""

import csv
import io
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from zipfile import ZipFile

import audit_inputs
import duckdb
import pilot_panel as panel
import pilot_screen as screen
import pv
import pytest
import replay_advantage as replay
from sensitivity import audit


def example(key, **changes):
    sample = {
        "Application Id": key,
        "Utility": "PGE",
        "Service County": "one",
        "Service City": "A",
        "Technology Type": "Solar PV",
        "System Size DC": "1.1115",
        "Customer Sector": "Residential",
        "Preceding Id": "",
        "Self Installer": "No",
        "CSLB Number": "012345.0",
        "App Approved Date": "2020-08-01",
    }
    return {**sample, **changes}


def classify(**fields):
    return screen.classify(example("x", **fields), "PGE")


def test_typed_applications_and_precision():
    first = classify()
    assert first.firm == "12345" and first.watts == 1112 and first.city == ("PGE", "ONE", "A")
    assert classify(**{"System Size DC": "10.000000000000002"}) == "size"
    assert classify(**{"System Size DC": "10"}).watts == 10000
    assert classify(**{"System Size DC": "-1"}) == "size"
    assert classify(**{"Self Installer": ""}) == "installer"
    assert classify(**{"Preceding Id": "earlier"}) == "prior"
    assert classify(**{"Technology Type": "Solar PV, Storage"}) == "technology"
    assert classify(**{"Customer Sector": "Commercial"}) == "sector"
    assert classify(**{"App Approved Date": ""}) == "date"
    assert classify(**{"Service County": "  "}) == "geography"
    with pytest.raises(ValueError):
        classify(**{"Utility": "SCE"})


def test_unknowns_and_training_ties():
    assert all(
        screen.license_id(k) == screen.UNKNOWN
        for k in ["", "0", "1234", "12345.1", "123456789", "A12345", "not known"]
    )
    v = Counter({"?": 30, "34567": 5, "23456": 5, "12345": 2})
    assert screen.top(v, 2) == ("23456", "34567")
    assert screen.share(v, "?") == Q(30, 42)
    f = screen.Frame({}, Counter())
    with pytest.raises(ValueError):
        f.peers(next(iter(screen.PILOTS)))


def test_total_variation_for_new_license_and_exit():
    local = ("PGE", "Y", "A")
    other = ("SCE", "Z", "B")
    inside = ("SCE", "Y", "C")
    frame = screen.Frame(
        {
            local: Counter({"12345": 6, "?": 4}),
            other: Counter({"23456": 10}),
            inside: Counter({"12345": 500}),
        },
        Counter(),
    )
    forecast = screen.predict(frame, local)
    assert forecast["23456"] == (0, 1, Q(1, 2))
    assert forecast["?"] == (Q(2, 5), 0, Q(1, 5))
    assert screen.loss(forecast, Counter({"23456": 8, "34567": 2})) == (1, Q(1, 5), Q(1, 2))
    assert screen.loss(forecast, Counter({"34567": 10})) == (1, 1, 1)


def test_window_edges_lag_and_dropped_month():
    place = ("PGE", "ONE", "A")
    dates = {place: 50}
    rows = [screen.Approval(place, 50 + d, "12345", 1, str(d)) for d in range(-25, 17)]
    sample = panel.select(rows, dates)
    assert len(sample) == 40
    assert all(r.total() == 12 for r in panel.panel(sample, dates).values())
    sample["PGE", "0"] = screen.Approval(place, 50, "12345", 10**4, "0")
    assert all(r.total() == 12 for r in panel.panel(sample, dates).values())
    with pytest.raises(ValueError, match="missing required"):
        panel.panel({}, dates)


def write_archive(path, rows):
    # Fixture labels only. The readers require 32 distinct leading headers.
    columns = list(example("x")) + [f"extra {i}" for i in range(21)]
    with ZipFile(path, "w") as z:
        for utility in ("PGE", "SCE"):
            for i, items in enumerate(rows):
                buf = io.StringIO()
                out = csv.DictWriter(buf, fieldnames=columns)
                out.writeheader()
                for r in items:
                    out.writerow({**r, "Utility": utility})
                buf.write("Generated test\r\n")
                z.writestr(f"{utility}_{i}.csv", buf.getvalue().encode("latin-1"))


def test_fixture_revision_duplicate_and_sql_precision(tmp_path):
    path = tmp_path / "revision.zip"
    dates = {("PGE", "ONE", "A"): screen.START + 34}
    allowed = example("n", **{"Technology Type": "Photovoltaic, External Inverter"})
    over = example("m", **{"System Size DC": "10.000000000000002"})
    write_archive(path, [[allowed], [over]])
    outcome = panel.read(path, dates, revised=True)
    assert outcome.counts == Counter(eligible=2, size=2, rows=4, footer=4)
    assert len(outcome.rows) == 1
    with duckdb.connect() as db:
        assert audit_inputs.load(db, path, "samples") == 2
        assert db.execute("select sum(watts) from samples").fetchone() == (2224,)
    write_archive(path, [[allowed], [allowed]])
    with pytest.raises(ValueError, match="Duplicate"):
        panel.read(path, dates, revised=True)


def test_fixture_original_and_utility_scoping(tmp_path):
    path = tmp_path / "outcome.zip"
    dates = {(k, "ONE", "A"): screen.START + 34 for k in ["PGE", "SCE"]}
    write_archive(path, [[example("same")]])
    one = panel.read(path, dates)
    assert len(one.rows) == 2 and panel.changes(one, one)["common"] == 2
    write_archive(path, [[example("same"), example("same")]])
    with pytest.raises(ValueError, match="duplicate"):
        panel.read(path, dates)


def test_counting_the_intersection_once():
    a = Counter({"?": 10, "12345": 20, "23456": 30})
    groups = {"L": {"12345"}, "X": {"23456", "12345"}}
    assert panel.portfolio(a, groups) == {"total": 60, "unknown": 10, "L": 20, "X": 50, "both": 20}


def test_original_vintage_and_unequal_weights():
    book = replay.read("pilot")
    for y in ("2022", "2025"):
        record = book[y]
        assert record["decisions"] == {"L": False, "M": False, "X": True}
        r = audit(record, book["peers"])["contrasts"]["X"]
        assert 0 < r["weighted_by_pre_watts"] < 0.4 < 9 < r["mean_points"]
        assert r["one_peer_pass"] == 4 and r["omit_city"][0] < 0
    paper = book["2022"]
    assert paper["exploration"]["pilot_applications"] == [3621, 4447]
    paper["markets"]["BYRON"]["watts"][2]["X"] += 1
    with pytest.raises(ValueError, match="contrast"):
        audit(paper, book["peers"])


def test_stage_ceiling_exhaustively():
    for a, b, c, d in product(range(5), repeat=4):
        feasible = [u + v for u in range(a + 1) for v in range(d + 1) if u + v <= b and u + v <= c]
        assert pv.flow(a, b, c, d) == max(feasible)
        for n in range(c + 1):
            # Finished intermediates can satisfy both upstream deficits.
            need = min(k for k in range(n + 1) if pv.flow(a + k, b + k, c, d) >= n)
            assert need == max(0, n - a - d, n - b)
    with pytest.raises(ValueError):
        pv.flow(3, 2, -1, 1)


def test_stage_challenge_and_missing_unit():
    obs = replay.read("stages-result")
    r = obs["rates_2025"]
    assert r["target_mw"] - r["double_wafer_mw"] == r["double_wafer_gap_mw"] == 37518
    assert obs["comparison"]["INDONESIA"]["excess_over_output_w"] == 4732955750
    assert obs["comparison"]["LAOS"]["excess_over_output_w"] < 0
    s = replay.read("stages")
    obs["mirror"]["842-360"]["isNetWgtEstimated"] = False
    with pytest.raises(ValueError, match="units"):
        replay.quantities(obs, s)
    s["2025"]["world_rate"][1] = s["2025"]["mainland_rate"][1]
    with pytest.raises(ValueError):
        pv.audit_stages(s)


def test_customs_nonempty_and_reconciled():
    obs = replay.read("stages-result")
    s = replay.read("stages")
    replay.quantities(obs, s)
    obs["imports"]["202512"]["reconciled"]["8541430010"][1] += 1
    with pytest.raises(ValueError, match="import flow"):
        replay.quantities(obs, s)


def test_file_receipts_and_dependencies():
    replay.file_checks()
    lock = replay.read("lock")
    assert len(lock["portfolio_sha256"]) == 64
    search = replay.read("search")
    assert len(search["queries"]) == 31
    assert sum(i["hits"] for i in search["queries"]) == 12
    replay.portfolios(lock, replay.read("pilot"))
