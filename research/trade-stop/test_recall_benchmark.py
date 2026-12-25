"""Exercise the recall benchmark on invented notices. No network or private input."""

import json

import pytest
import recall_benchmark as bench

PARAMS = {
    "start": "2012",
    "rule_start": "2003",
    "test_start": "2024-01-01",
    "temperature": 0.1,
    "strength": 2,
    "rule_minimum": 1,
    "rule_share": 0.5,
    "minimum_positives": 5,
}


def notice(number, date, maker, importer, countries, product="Invented kettles"):
    def firm(name):
        return [{"Name": name}] if name else []

    return {
        "RecallID": number,
        "RecallDate": date + "T00:00:00",
        "Title": f"Brand{number} Recalls {product} Due to Invented Hazard",
        "Description": "Made in China SECRET",
        "Products": [{"Name": product}],
        "Manufacturers": firm(maker),
        "Importers": firm(importer),
        "Distributors": [],
        "ManufacturerCountries": [{"Country": c} for c in countries],
    }


def corpus():
    rows = []
    for i in range(40):
        china = i % 2 == 0
        rows.append(
            notice(
                i,
                f"20{12 + i // 4}-0{1 + i % 4}-01",
                None if china else "Domestic Works Inc., of Dayton, Ohio",
                "Harbor Import LLC, of Reno, Nev." if china else None,
                ["China"] if china else ["United States"],
                "Electric kettles" if china else "Steel ladders",
            )
        )
    return rows + [
        notice(100, "2024-01-02", None, "Harbor Import, of Reno, Nev.", ["China"]),
        notice(101, "2024-01-02", None, "New Trader, of Boise, Idaho", ["Vietnam"]),
        notice(102, "2024-02-02", "Domestic Works, of Dayton, Ohio", None, ["United States"]),
        notice(103, "2024-02-02", "Far Works, of China", "New Trader, of Boise, Idaho", ["China"]),
        notice(104, "2024-03-02", None, "New Trader, of Boise, Idaho", ["China", "Vietnam"]),
        notice(105, "2024-03-02", None, None, []),
    ]


def prepare(root, rows):
    (root / bench.RAW).write_text(json.dumps(rows))
    bench.split(root)
    return bench.load(root)


@pytest.mark.parametrize(
    ("name", "country"),
    [
        ("Trane U.S. Inc., of Tyler, Texas", "United States"),
        ("China Power Flamingo Ltd., of China", "China"),
        ("Lekker, of Cambridge, Ontario Canada", "Canada"),
        ("Mill, of the Netherlands", "Netherlands"),
        ("Panel Co., of Zhejiang in China (panels)", "China"),
        ("Works, of Santa Fe, New Mexico", "United States"),
        ("China Trading Company", None),
        ("Gree Electric Appliances, Inc. of Zhuhai", None),
    ],
)
def test_addresses(name, country):
    assert bench.address_country(name) == country


def test_labels_keep_every_country_and_mark_components():
    assert bench.label_countries(["United States and Mexico"])[0] == ["Mexico", "United States"]
    assert bench.label_countries(["Bosnia and Herzegovina"])[0] == ["Bosnia and Herzegovina"]
    found, bad, component = bench.label_countries(["China (plug)", "Taiwan (power supply)"])
    assert (found, bad, component) == (["China", "Taiwan"], [], True)
    assert bench.label_countries(["Various countries"])[:2] == ([], ["various countries"])


def test_split_hides_labels_and_origin_text(tmp_path):
    prepare(tmp_path, corpus())
    text = (tmp_path / "recall-inputs.json").read_text()
    assert "SECRET" not in text and "Countries" not in text
    assert bench.product_words(["Chinese kettles from Hong Kong"]) == ["from", "kettles"]


def test_test_period_labels_cannot_change_frozen_calls(tmp_path):
    rows = corpus()
    features, reported = prepare(tmp_path, rows)
    first = bench.predictions(features, reported, PARAMS)
    changed = {i: (["Peru"] if i >= 100 else v) for i, v in reported.items()}
    second = bench.predictions(features, changed, PARAMS)
    for a, b in zip(first, second, strict=True):
        for row in (a, b):
            row["calls"].pop("links, rolling")
            row["probability"].pop("full, rolling links")
        assert a == b


def test_rolling_links_use_strictly_earlier_notices(tmp_path):
    features, reported = prepare(tmp_path, corpus())
    rows = {r["id"]: r for r in bench.predictions(features, reported, PARAMS)}
    assert rows[100]["calls"]["links"] == ["China"]
    assert rows[101]["calls"]["links, rolling"] == []
    assert rows[103]["calls"]["links, rolling"] == ["Vietnam"]
    assert rows[104]["calls"]["links"] == []
    assert not rows[101]["known"] and rows[100]["known"]


def test_manufacturer_evidence_moves_the_estimate(tmp_path):
    features, reported = prepare(tmp_path, corpus())
    rows = {r["id"]: r for r in bench.predictions(features, reported, PARAMS)}
    p = rows[102]["probability"]
    assert p["+manufacturer history"]["China"] < p["no manufacturer evidence"]["China"]


def test_unknown_calls_reduce_recall_without_becoming_false_positives():
    row = {"truth": ["China"], "calls": {"x": []}}
    other = {"truth": ["Vietnam"], "calls": {"x": ["China"]}}
    got = bench.confusion([row, other], "x", "China")
    assert (got["unknown_positive"], got["fp"], got["recall"], got["coverage"]) == (1, 1, 0, 0.5)
    assert bench.auc([(0.1, False), (0.5, True), (0.5, False), (0.9, True)]) == 0.875


def test_lock_blocks_changed_predictions_and_results_stay_aggregate(tmp_path, monkeypatch):
    monkeypatch.setattr(bench, "LOCK", tmp_path / "lock.json")
    monkeypatch.setattr(bench, "RESULT", tmp_path / "result.json")
    prepare(tmp_path, corpus())
    candidate = bench.predict(tmp_path, PARAMS)
    result = bench.score(tmp_path, candidate)
    assert not bench.LOCK.exists() and not bench.RESULT.exists()
    assert result["label_status"] == {"labelled": 5, "missing": 1}
    assert result["label_sets"]["China and others"] == 1
    assert "harbor" not in json.dumps(result).lower()
    path = tmp_path / "recall-predictions.json"
    path.write_text(path.read_text().replace('"known": true', '"known": false', 1))
    with pytest.raises(SystemExit, match="differs"):
        bench.score(tmp_path, candidate)


def test_combined_rule_uses_links_only_when_no_foreign_address_is_present():
    def row(address, links, truth):
        calls = {"address": address, "links": links}
        estimate = {n: {"China": 0.6} for n in ("no manufacturer evidence", "full")}
        return {
            "date": "2024-01-01",
            "cluster": truth[0] + links[0],
            "truth": truth,
            "calls": calls | {n: [] for n in ("maker address", "manufacturer links")},
            "probability": estimate,
            "maker_named": False,
            "maker_foreign": False,
        }

    rows = [
        row(["United States"], ["China"], ["China"]),
        row(["Vietnam"], ["China"], ["Vietnam"]),
    ]
    got = bench.explore(rows)
    combined = got["combined_rules"]["foreign address, then links"]
    assert (combined["tp"], combined["fp"], combined["tn"]) == (1, 0, 1)
    assert got["reported_country_when_links_wrongly_call_china"] == {"Vietnam": 1}


def test_interval_matches_direct_counts():
    rows = [
        {
            "cluster": str(i // 2),
            "truth": ["China"] if i % 3 else ["Peru"],
            "calls": {"a": ["China"], "b": ["China"] if i % 3 else ["Peru"]},
            "probability": {"p": {"China": 0.5}, "q": {"China": 1.0 if i % 3 else 0.0}},
        }
        for i in range(30)
    ]
    share = [bench.confusion(rows, n, "China")["correct_of_all"] for n in ("a", "b")]
    got = bench.interval(rows, "a", "b", "correct_of_all", draws=200)
    assert got["difference"] == round(share[1] - share[0], 4)
    assert got["low"] <= got["difference"] <= got["high"] and got["clusters"] == 15
    assert bench.interval(rows, "p", "q", "brier", draws=50)["difference"] == -0.25
