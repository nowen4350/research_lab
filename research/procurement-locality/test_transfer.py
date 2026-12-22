import csv
import importlib.util
import random
from pathlib import Path
from zipfile import ZipFile

import pytest

HERE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("procurement_transfer", HERE / "transfer.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def award(i, group, label, date="2025-01-01", recipient=None):
    return study.Award(str(i), date, date, recipient or f"r{i}", group, group[0], label)


def simulated(seed=1):
    """Families differ and groups vary around them. Test groups are mostly sparse."""
    rng = random.Random(seed)
    rows = []
    for f, center in (("A", 0.2), ("B", 0.8)):
        for g in range(60):
            rate = min(0.95, max(0.05, rng.gauss(center, 0.05)))
            for date in ["2025-01-01"] * (g % 4) + ["2025-08-01"] * 5:
                rows.append(award(len(rows), f"{f}{g}", int(rng.random() < rate), date))
    return rows


def test_recipients_joined_through_a_parent_share_a_fold():
    rows = [("", "", "", u, p) for u, p in (("c", "p"), ("d", "p"), ("d", "q"), ("e", "q"))]
    rows.append(("", "", "", "x", None))
    cluster = study.related(rows)
    assert len({cluster[u] for u in "cde"}) == 1
    assert cluster["x"] != cluster["c"]


def test_prior_strength_tracks_variation_between_groups():
    alike = [(5, 10)] * 40
    varied = [(1, 10), (9, 10)] * 20
    mean, strong = study.fit_prior(alike)
    assert mean == pytest.approx(0.5, abs=0.01)
    assert strong > 500
    assert study.fit_prior(varied)[1] < 2


def test_forecasts_ignore_test_and_gap_labels():
    rows = simulated()
    rows.append(award("gap", "A1", 1, "2025-05-01"))
    changed = [a._replace(label=1 - a.label) if a.date >= study.TRAIN_END else a for a in rows]
    assert study.forecast(rows) == study.forecast(changed)
    older = [a._replace(label=1 - a.label) if a.date < study.TRAIN_END else a for a in rows]
    assert study.forecast(rows) != study.forecast(older)


def test_forecast_excludes_the_same_recipient():
    rows = [award(i, "A1", i % 2) for i in range(40)]
    rows += [award(f"own{i}", "Z9", 1, recipient="same") for i in range(9)]
    rows.append(award("test", "Z9", None, "2025-08-01", "same"))
    result = study.forecast(rows)[0]["test"]
    assert result["support"] == 0
    assert not result["family_seen"]
    assert result["p"][0] == result["p"][1]


def test_pooling_transfers_when_families_carry_signal():
    rows = simulated()
    forecasts = {"awards": study.forecast(rows)[0], "recipients_equal": study.forecast(rows, 1)[0]}
    result = study.report(rows, forecasts)
    for scope in (result["primary_support_0_4"], result["support"]["0"]):
        for name in ("global", "group_rate"):
            assert scope[f"eb_family_minus_{name}"]["recipient_bootstrap_95"][1] < 0
    assert sum(part["awards"] for part in result["support"].values() if part) == 600


def test_scores_and_missing_label_bounds():
    rows = [award(1, "A1", 1), award(2, "A1", None)]
    forecasts = {"1": {"p": (0.5, 1, 0.5, 0.5)}, "2": {"p": (0.5, 1, 0.5, 0.5)}}
    result = study.evaluate(rows[:1], forecasts)
    assert result["models"]["global"]["brier"] == 0.25
    assert "observed" not in result["models"]["global"]["bins"][0]
    limits = study.bounds(rows, forecasts)
    assert limits["eb_family_minus_global"] == [0, 0]
    assert limits["eb_family_minus_group_rate"] == [-0.25, 0.25]


def test_reader_keeps_first_actions_and_missing_places(tmp_path):
    names = [
        "contract_award_unique_key",
        "action_date",
        "last_modified_date",
        "modification_number",
        "funding_agency_code",
        "recipient_uei",
        "recipient_parent_uei",
        "product_or_service_code",
        "recipient_country_code",
        "primary_place_of_performance_country_code",
        "recipient_state_code",
        "primary_place_of_performance_state_code",
    ]
    day = ("2025-01-01", "2025-01-02")
    rows = [
        ("a", *day, "0", "999", "u", "p", "1234", "USA", "USA", "S1", "S1"),
        ("a", *day, "P00001", "999", "u", "p", "1234", "USA", "USA", "S1", "S2"),
        ("b", *day, "0", "097", "u", "p", "1234", "USA", "USA", "S1", "S1"),
        ("c", *day, "0", "999", "v", "", "R123", "USA", "", "S1", ""),
        ("d", *day, "0", "999", "v", "", "R123", "USA", "CAN", "S1", ""),
        ("e", *day, "0", "999", "v", "", "R123", "CAN", "USA", "", "S1"),
    ]
    with (tmp_path / "part.csv").open("w", newline="") as stream:
        csv.writer(stream).writerows([names, *rows])
    with ZipFile(tmp_path / "contracts.zip", "w") as archive:
        archive.write(tmp_path / "part.csv", "part.csv")
    awards, counts = study.prepare(study.read_archive(str(tmp_path / "contracts.zip")))
    assert [(a.key, a.group, a.family, a.label) for a in awards] == [
        ("a", "999:1234", "12", 1),
        ("c", "999:R123", "R", None),
    ]
    assert counts == {
        "first_actions": 4,
        "performed_abroad": 1,
        "recipient_not_in_us_state": 1,
        "eligible": 2,
    }
