import csv
import importlib.util
import random
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pytest

# An unrelated study also imports a top-level transfer.py during collection.
HERE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("procurement_transfer", HERE / "transfer.py")
local_transfer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(local_transfer)
with patch.dict(sys.modules, transfer=local_transfer):
    import holdout as study


def award(i, group, label, recipient=None, date="2025-01-01"):
    return local_transfer.Award(str(i), date, date, recipient or f"r{i}", group, group[0], label)


def world(signal, seed=3):
    """Two families of sparse groups. `signal` separates their rates."""
    rng = random.Random(seed)
    train, test = [], []
    for family, rate in (("A", 0.5 - signal), ("B", 0.5 + signal)):
        for g in range(150):
            for part, n in ((train, g % 4), (test, 2)):
                for _ in range(n):
                    i = len(train) + len(test)
                    part.append(award(i, f"{family}{g}", int(rng.random() < rate)))
    return train, test


@pytest.fixture(autouse=True)
def fewer(monkeypatch):
    monkeypatch.setattr(study, "SHUFFLES", 20)
    monkeypatch.setattr(study, "REPEATS", 400)


@pytest.mark.parametrize(("signal", "supported"), [(0.35, True), (0, False)])
def test_only_informative_families_pass(signal, supported):
    train, test = world(signal)
    hidden = [a._replace(label=None) for a in test]
    rows = study.forecast(study.Model(train), hidden)
    result = study.report(test, [], {"main": rows, "vintage": rows})
    assert result["supported"] is supported
    assert result["primary"]["awards"] == len(test) == 600
    assert (result["primary"]["shuffle_p"] < 0.05) is supported


def test_family_prior_excludes_target_group_and_fallback_is_support():
    train = [award(i, "A1", 1) for i in range(4)] + [award(9, "B1", 0)]
    model = study.Model(train)
    model.rates = [0.3, 0.4, 0.5, 0.6]
    # A1 is the only group in its family, so its prior is the support rate.
    fitted = model.real | {"strength": 1, "pull": 1}
    expected = (4 + model.rates[1]) / 5
    assert model.predict(fitted, "A1", "A") == pytest.approx(expected)
    assert model.predict(fitted, "Z1", "Z") == model.rates[0]


def test_tuning_matches_a_brute_force_refit_without_the_recipient():
    train, _ = world(0.3)
    train += [award("x", "A1", 1, "same"), award("y", "A2", 0, "same")]
    model = study.Model(train)
    pull, strength = 4, 2
    total = 0
    for recipient, group, label, weight, b in model.sparse:
        links = {k: v for k, v in model.links.items() if k[0] != recipient}
        own = [v[0] for k, v in links.items() if k[1] == group]
        other = [v[1] for k, v in links.items() if k[1] != group and k[1][0] == group[0]]
        prior = min(0.99, max(0.01, model.rates[b] + sum(other) / (len(other) + pull)))
        p = (sum(own) + strength * prior) / (len(own) + strength)
        total += weight * (p - label) ** 2
    study_grid = study.STRENGTHS
    study.STRENGTHS = (strength,)
    try:
        loss = model.tune(model.families, pulls=(pull,))["loss"]
    finally:
        study.STRENGTHS = study_grid
    assert loss == pytest.approx(total / sum(row[3] for row in model.sparse))


def test_shuffle_keeps_labels_within_support():
    families = {f"g{i}": "AB"[i % 2] for i in range(20)}
    strata = {g: int(g[1:]) // 10 for g in families}
    result = study.permute(families, strata, random.Random(1))
    assert result != families
    for s in (0, 1):
        groups = [g for g in families if strata[g] == s]
        assert sorted(result[g] for g in groups) == sorted(families[g] for g in groups)


def test_selection_excludes_known_clusters_and_repeats():
    def row(key, uei, parent=None, us=True, date="2025-11-01"):
        return (key, date, date, uei, parent, "999", "1234", us)

    old = [row("o1", "a", "p"), row("dup", "z")]
    new = [
        row("dup", "n1"),
        row("n2", "a"),
        row("n3", "b", "p"),
        row("n4", "c", us=False),
        row("n5", "d"),
        row("n6", "e"),
        row("n6", "e"),
        row("n7", None),
    ]
    awards, counts = study.select(old, new)
    assert [a.key for a in awards] == ["n5"]
    assert awards[0].label is None
    assert counts == {
        "first_actions": 8,
        "award_in_fy2025": 1,
        "recipient_cluster_in_fy2025": 2,
        "recipient_not_in_us_state": 1,
        "repeated_first_action": 2,
        "missing_recipient_or_code": 1,
        "forecast": 1,
    }


def test_features_ignore_outcomes_and_labels_use_the_first_action(tmp_path):
    assert "performance" not in study.FEATURES
    names = [
        "contract_award_unique_key",
        "contract_transaction_unique_key",
        "action_date",
        "last_modified_date",
        "modification_number",
        "funding_agency_code",
        "recipient_uei",
        "recipient_parent_uei",
        "product_or_service_code",
        "recipient_country_code",
        "recipient_state_code",
        "primary_place_of_performance_country_code",
        "primary_place_of_performance_state_code",
    ]

    def archive(name, places):
        rows = [
            (key, f"{key}{mod}", f"2025-11-0{day}", "2025-11-09", mod, "999", key, "", "1234",
             "USA", "S1", *place)
            for (key, mod, day), place in places.items()
        ]  # fmt: skip
        with (tmp_path / "part.csv").open("w", newline="") as stream:
            csv.writer(stream).writerows([names, *rows])
        with ZipFile(tmp_path / name, "w") as target:
            target.write(tmp_path / "part.csv", "part.csv")
        return str(tmp_path / name)

    keys = [("a", "0", 1), ("a", "P1", 2), ("b", "0", 1), ("c", "0", 1)]
    places = [("USA", "S1"), ("USA", "S2"), ("CAN", ""), ("USA", "")]
    path = archive("one.zip", dict(zip(keys, places, strict=True)))
    other = archive("two.zip", dict.fromkeys(keys, ("USA", "S9")))
    assert study.read(path, study.FEATURES) == study.read(other, study.FEATURES)
    awards, _ = study.select([], study.read(path, study.FEATURES))
    labeled, abroad, revisions = study.attach(awards, study.read(path, study.OUTCOMES))
    assert [(a.key, a.label) for a in labeled] == [("a", 1), ("c", None)]
    assert [a.key for a in abroad] == ["b"]
    assert revisions == {"with_later_action": 1, "label_changed_by_latest": 1}


def test_missing_label_bounds():
    rows = {k: {"family": 1, "support_rate": 0.5, "shuffled": [0.5], "support_group": 0.5,
                "global": 0.5} for k in "12"}  # fmt: skip
    awards = [award(1, "A1", 1), award(2, "A1", None)]
    assert study.bounds(awards, rows)["support"] == [-0.25, 0.25]
