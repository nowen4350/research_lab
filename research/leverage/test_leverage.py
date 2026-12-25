"""Negative controls, exact integer comparisons and independent tiny enumerations."""

from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import product

import articles
import company_graph
import documentation
import duckdb
import forecasts
import games
import hudson_test
import magnet_test
import mixtures
import origin_test
import payment_test
import publishing
import pytest
import quantities
import roster
import shipments
import terms_test
import weights
from leverage_replay import corporate, files, saved, shared_suffix


def test_frozen_predictions():
    articles.test_counts()
    magnet_test.test_score_boundaries()


def item(partner=156, units=9):
    return {
        "period": "202501",
        "freqCode": "M",
        "typeCode": "C",
        "reporterCode": 842,
        "flowCode": "M",
        "partnerCode": partner,
        "partner2Code": 0,
        "customsCode": "C00",
        "motCode": 0,
        "cmdCode": "850511",
        "classificationCode": "H6",
        "netWgt": 99,
        "isNetWgtEstimated": True,
        "altQtyUnitAbbr": "u",
        "altQtyUnitCode": 5,
        "isAltQtyEstimated": False,
        "altQty": units,
    }


def test_no_mirror_substitution():
    r = item()
    doc = {"count": 2, "data": [item(0, 11), r]}
    assert articles.counts(doc, 202501) == (9, 11)
    r["altQtyUnitAbbr"] = "N/A"
    r["altQty"] = 0
    assert articles.counts(doc, 202501) == (None, 11)
    with pytest.raises(ValueError):
        magnet_test.kg(doc, 202501)
    exp = item(842) | {"reporterCode": 156, "flowCode": "X"}
    assert magnet_test.kg({"count": 1, "data": [exp]}, 202501) is None
    with pytest.raises(ValueError):
        articles.counts({"count": 2, "data": [item(0, 8), item()]}, 202501)
    with pytest.raises(ValueError):
        articles.counts({"count": 2, "data": [item(), item()]}, 202501)


def test_missing_is_not_catchup():
    v = {"202403": 10, "202404": 5, "202405": 3, "202503": 4, "202504": 6, "202505": 8}
    assert shipments.path(v, 2025, 3, 5) == {
        "months": 3,
        "minimum": -6,
        "lowest_month": 3,
        "first_return": 5,
        "final": 0,
    }
    result = shipments.path(v | {"202504": None}, 2025, 3, 5)
    assert result["first_return"] is None and result["months"] == 1 and result["final"] == -6
    assert shipments.pair(v | {"202504": None}, 2025, [3, 4]) == [15, None]


def test_omitted_and_unlisted():
    lines = {str(i): 100 + i for i in range(10)}
    total = sum(lines.values())
    assert quantities.interval(total + 2, lines, "X") == (0, 8)
    assert quantities.interval(total + 1000, lines, "X") == (0, 100)
    assert quantities.interval(total + 1000, lines, "2") == (102, 102)
    assert quantities.interval(13, {"A": 13}, "X") == (0, 0)
    with pytest.raises(ValueError):
        quantities.interval(13, {"A": 1}, "X")
    with pytest.raises(ValueError):
        quantities.interval(5, lines, "X")


def test_fraction_enclosure():
    for low, h, z, w in product(range(4), repeat=4):
        if h < low or w < z or low + z == 0:
            continue
        bounds = quantities.shares({"China_g": [low, h], "others_g": [z, w]})
        values = [Fraction(a, a + b) for a, b in product(range(low, h + 1), range(z, w + 1))]
        assert bounds == (min(values), max(values))


def test_layered_mass():
    total, parts = mixtures.unpack({"HFC-32": 1, "R-454B": 10, "unknown": 5, "R-410A": 2})
    assert total == 13000 and parts["HFC-32"] == 8890 and parts["HFC-125"] == 1000
    assert all(0 < sum(v) <= 1000 and len(v) == 4 for v in mixtures.SPLITS.values())
    for a, b in product(range(7), repeat=2):
        for d in range(a + b + 1):
            out, gap = mixtures.balance({"X": d + 3}, [Counter(X=2), Counter(X=1)], [a, b])
            xs = [i + 2 for i in range(a + 1) for j in range(b + 1) if i + j == d]
            assert out["X"]["china_mg"] == [min(xs), max(xs)] and gap == d
    with pytest.raises(ValueError, match="joint"):
        mixtures.balance({"X": 10, "Y": 9}, [Counter(), Counter()], [5, 5])


def test_clock_and_overlaps():
    assert forecasts.interpolate(1480, 2500)["equal_mass_bp"] == 1684
    assert forecasts.interpolate(0, 0)["constant_conditional_hazard_bp"] == 0
    assert forecasts.overlap(650, 1000) == {"both_bp": [0, 650], "either_bp": [1000, 1650]}
    assert forecasts.overlap(8000, 9000)["both_bp"] == [7000, 8000]
    for x in (-1, 1.2, 0.11111):
        with pytest.raises(ValueError):
            forecasts.bp(x)
    with pytest.raises(ValueError):
        forecasts.interpolate(100, 5)
    with pytest.raises(ValueError):
        forecasts.extract('{"id":34363,{"id":34363,', {}, "2028")


def test_timing_and_tie_breaks():
    g = games.Game()
    assert [games.observed(g, e, 3) for e in (4, 5)] == [0, 1]
    assert [games.hidden(g, 3, i, 8)["action"] for i in range(9)] == [1, 1, 1, 1, 1, 2, 0, 0, 0]
    with pytest.raises(ValueError):
        games.hidden(g, 3, 10, 8)
    assert games.contract(14, 11, 0)["seller"] - games.contract(14, 11, 4)["seller"] == 7
    assert games.contract(11, 14, 0)["seller"] - games.contract(11, 14, 4)["seller"] == -2
    assert games.fixed((3, -5, 2, 4), (3, -5, 2, 4)) == [[0, 1], [1, 0]]
    # Opposite best responses may have no fixed point.
    assert games.fixed((3, -5, 2, 4), (-3, 5, 2, 4)) == []


def test_not_a_complete_index():
    def entry(h):
        return {"size": 12, "lfs": {"size": 12, "sha256": h * 64}}

    names = {"a.safetensors": entry("a"), "b.safetensors": entry("b")}
    idx = {
        "metadata": {"total_size": 18},
        "weight_map": {"x": "a.safetensors", "y": "b.safetensors"},
    }
    assert weights.storage(names, idx)["listed_bytes"] == 24
    for bad in ({"a.safetensors": entry("a")}, names | {"b.safetensors": entry("a")}):
        with pytest.raises(ValueError):
            weights.storage(bad, idx)
    with pytest.raises(ValueError):
        weights.verify_blob(b"abc", {"blobId": "f" * 40, "size": 3})


def test_graph_stops_at_source():
    graph = corporate()
    assert len(graph["edges"]) > 50
    results = list(company_graph.query(graph, "carrier corporation"))
    assert results and all("recalled" not in r for r in results)
    assert any("consolidated_by" in r for r in results)
    conflict = list(company_graph.query(graph, "tonglee"))
    assert any("reported_parent" in r for r in conflict)
    assert sum("equity_interest" in r for r in conflict) == 2
    with pytest.raises(ValueError):
        list(company_graph.query(graph, "fictional_312"))
    info = deepcopy(saved("companies"))
    info["registry"] = []
    with pytest.raises(ValueError, match="registry"):
        company_graph.build(saved("relationships"), info, saved("purchases"), files())


def model_record(size=100_000_000_000):
    return {
        "author": "X",
        "id": "X/Test",
        "private": False,
        "gated": False,
        "disabled": False,
        "createdAt": "2026-01-01T00:00:00Z",
        "pipeline_tag": "text-generation",
        "safetensors": {"totalFileSize": size},
        "sha": "a" * 40,
        "siblings": [
            {"rfilename": k}
            for k in ["README.md", "model.safetensors.index.json", "model.safetensors"]
        ],
        "tags": ["license:mit"],
    }


def test_panel_scope_and_dates():
    r = model_record()
    assert roster.inspect(r)["tagged"]
    assert not roster.inspect(model_record(99_999_999_999))["passes"]
    assert not roster.inspect({**r, "tags": ["license:mit", "license:other"]})["tagged"]
    assert not roster.inspect({**r, "id": "X/Name-awq"})["passes"]
    assert roster.inspect({**r, "gated": "auto"}) is None
    assert roster.count("X", [r])["2026"]["quarters"] == [1]
    assert (
        roster.count("X", [{**r, "createdAt": "2026-01-01T01:00:00+02:00"}])["2025"]["passes"] == 1
    )
    assert not roster.count("Y", [r])["complete_response"]
    with pytest.raises(ValueError):
        roster.count("X", [r, r])


def test_partial_response_is_not_a_negative():
    published = roster.count("X", [model_record()])
    empty = roster.count("X", [])
    negative = roster.count("X", [model_record(0)])
    rows = dict.fromkeys(roster.KNOWN + roster.OTHER, empty)
    assert roster.decision(rows)["joint"] == "open"
    rows.update(dict.fromkeys(roster.OTHER[:4], published))
    assert roster.decision(rows)["joint"] == "passes"
    rows.update(dict.fromkeys(roster.OTHER[3:], negative))
    assert roster.decision(rows)["joint"] == "fails"


def test_textual_match_is_limited(tmp_path):
    row = model_record()
    link = f"https://huggingface.co/X/Test/raw/{row['sha']}/"
    file = tmp_path / "x"
    file.write_text("---\nlicense: mit\n---\n")
    assert publishing.evidence(row, tmp_path, {link + "README.md": "x"}, {}) == ("x", "card")
    row["siblings"].append({"rfilename": "LICENSE"})
    reference = {"mit": "permissionisherebygrantedxyz"}
    file.write_text("header\nPermission is hereby granted xyz")
    args = (row, tmp_path, {link + "LICENSE": "x"}, reference)
    assert publishing.evidence(*args) == ("x", "mit")
    file.write_text("Permission is hereby granted xyz unless stated")
    with pytest.raises(ValueError):
        publishing.evidence(*args)
    with pytest.raises(ValueError):
        publishing.body("apache-2.0", "Apache License Version 2.0, truncated")


def test_reused_dates_need_their_own_relationship():
    rows = list(company_graph.query(corporate(), "ingram"))
    assert any("indirect_control" in row and "before 2021-07-02" in row for row in rows)
    assert any("133 reports, 14 primes" in row for row in rows)
    other = list(company_graph.query(corporate(), "lexmark"))
    assert any("investor_consortium" in row for row in other)
    assert all("indirect_control" not in row for row in other)
    assert any("label_correspondence" in row for row in company_graph.query(corporate(), "jinan"))


def test_ambiguous_and_missing_origin_stay_open():
    with duckdb.connect() as db:
        db.execute("""
            CREATE TEMP TABLE annual (
                action_day DATE,amount INTEGER,recipient_name VARCHAR,recipient_name_raw VARCHAR,
                transaction_description VARCHAR,award VARCHAR,action_id VARCHAR,psc VARCHAR,
                origin VARCHAR,country VARCHAR
            )
        """)
        assert origin_test.score(db)["decision"] == "open"
        db.execute("""
            INSERT INTO annual VALUES
                ('2019-01-07',247000,'Toner Connect, LLC',NULL,'forklift','x','1','3930',NULL,'USA')
        """)
        assert origin_test.score(db)["decision"] == "open"
        db.execute("UPDATE annual SET origin='US'")
        assert origin_test.score(db)["decision"] == "passes"
        db.execute("UPDATE annual SET origin='CHN'")
        assert origin_test.score(db)["decision"] == "fails"
        db.execute("INSERT INTO annual SELECT * FROM annual")
        assert origin_test.score(db)["decision"] == "open"


def test_holdout_requires_same_action():
    with duckdb.connect() as db:
        db.execute("""
            CREATE TEMP TABLE annual AS SELECT * FROM (VALUES
              ('a','k1','HUdson Technologies Co.',NULL,'Hudson Technologies Co.',NULL),
              ('a','k2','Other',NULL,'Hudson Technologies Inc',NULL),
              ('b','k3',NULL,'Hudson Technologies Company',NULL,'Hudson Technologies Incorporated'),
              ('c','k4','Hudson Technologies Corporation',NULL,'Hudson Technologies Inc',NULL)
            ) t(award,action_id,recipient_name,recipient_name_raw,recipient_parent_name,
                recipient_parent_name_raw)
        """)
        for col, kind, value in (
            ("buyer", "VARCHAR", "'X'"),
            ("origin", "VARCHAR", "'US'"),
            ("amount", "INTEGER", "1"),
            ("action_day", "DATE", "'2024-10-01'"),
        ):
            db.execute(f"ALTER TABLE annual ADD COLUMN {col} {kind} DEFAULT {value}")

        def result():
            return hudson_test.score(db, 2025)

        first = result()
        assert first["awards"] == 2 and first["paired"] == first["short"] == first["full_name"] == 1
        assert hudson_test.decision({"2025": first, "2026": first}) == "passes"
        db.execute("UPDATE annual SET action_day=DATE '2025-04-01' WHERE award='b'")
        second = result()
        assert second["paired"] == 0 and second["actions"] == 1
        assert hudson_test.decision({"2025": first, "2026": second}) == "fails"
        assert hudson_test.decision({"2025": first}) == "open"
        db.execute("UPDATE annual SET award=''")
        assert hudson_test.decision({"2025": first, "2026": result()}) == "open"


def test_label_is_not_identity():
    graph = corporate()
    labels = list(company_graph.query(graph, "hlabel"))
    assert len(labels) == 2 and any("unresolved_name" in x for x in labels)
    assert all("reports_contract" not in x for x in labels)
    data = deepcopy(saved("relationships"))
    for e in data["edges"]:
        if e["from"] == "hlabel":
            e["relation"] = "same_entity"
    with pytest.raises(ValueError, match="Unconfirmed"):
        company_graph.build(data, saved("companies"), saved("purchases"), files())
    rows = list(company_graph.query(graph, "78591426"))
    assert len(rows) == 4 and any("mark_role_31" in row for row in rows)


def test_matching_tail_requires_one_sentence():
    prefix = "We will continue to follow "
    a = prefix + "Alpha on Taiwan from these actions."
    b = prefix + "Beta on TAIWAN from these actions."
    assert shared_suffix(a, b) == 5
    with pytest.raises(ValueError, match="isolate"):
        shared_suffix(a + a, b)
    with pytest.raises(ValueError, match="Unexpected"):
        shared_suffix(b.replace("TAIWAN", "elsewhere"), a)


def test_entry_and_relief_are_separate():
    base = games.Game()
    success = games.compare(base, 3)
    failed = games.compare(base, 3, 1)
    assert success["starts"] and not success["backing"] and success["action"] == 1
    assert failed["starts"] and failed["backing"] and failed["action"] == 0
    assert success["realized_loss"] == 9 < failed["realized_loss"] == 14
    no_entry = games.compare(base, 5)
    assert not no_entry["starts"] and not no_entry["backing_if_started"] and no_entry["backing"]
    assert not games.dispute(4, 9, 5, 5, 0, 5, 3, -1)["starts"]
    assert games.dispute(4, 9, 4, 2, 0, 5, 3, -1)["backing"]


def test_amount_cannot_substitute_for_the_term():
    with duckdb.connect() as db:
        db.execute("""
            CREATE TABLE annual AS SELECT 'x' AS award, '1' AS action_id,'USA' AS origin,
             'USA' AS country,165109.50::DECIMAL(24,2) AS amount,
              NULL::VARCHAR AS recipient_name, 'VizoCom ICT' AS recipient_name_raw,
             DATE '2019-05-22' AS action_day,'device' AS transaction_description
        """)
        assert payment_test.score(db)["decision"] == "open"
        db.execute("UPDATE annual SET transaction_description='antenna'")
        assert payment_test.score(db)["decision"] == "passes"
        db.execute("UPDATE annual SET origin='CHN'")
        assert payment_test.score(db)["decision"] == "fails"
        db.execute("UPDATE annual SET amount=amount+0.01")
        assert payment_test.score(db)["decision"] == "open"
        db.execute("UPDATE annual SET amount=amount-0.01, action_day=DATE '2019-05-23'")
        assert payment_test.score(db)["decision"] == "open"


def test_comparison_requires_matching_separate_body():
    r = model_record()
    raw = "Copyright test\nPermission is hereby granted, sample."
    reference = {"mit": terms_test.body("mit", raw)}
    assert terms_test.classify(r, {}, reference) == "no_file"
    r["siblings"].append({"rfilename": "LICENSE"})
    [url] = terms_test.sources(r)
    assert terms_test.classify(r, {}, reference) == "unread"
    assert terms_test.classify(r, {url: "MIT license"}, reference) == "different"
    assert terms_test.classify(r, {url: raw + " more terms"}, reference) == "different"
    assert terms_test.classify(r, {url: raw.upper()}, reference) == "mit"
    r["tags"].append("license:other")
    assert terms_test.classify(r, {url: raw}, reference) == "untagged"
    assert terms_test.decision(32, 0) == "fails"
    assert terms_test.decision(32, 1) == "open"
    assert terms_test.decision(33, 0) == "passes"


def test_documentation_regression():
    row = deepcopy(saved("documentation"))
    assert documentation.check(row, saved("publishers")) == "passes"
    a, b = (row["totals"][y] for y in ("2025", "2026"))
    outcomes = [
        Fraction(y, b["no_file"]) - Fraction(x, a["no_file"])
        for x in range(a["no_file"] + 1)
        for y in range(b["no_file"] + 1)
        if (a["matched"] + x) * b["listings"] <= (b["matched"] + y) * a["listings"]
    ]
    assert len(outcomes) == 455 and min(outcomes) == Fraction(5, 18)
    row["by_account"]["Qwen"]["2025"]["matched"] += 1
    with pytest.raises(ValueError, match="Cohort"):
        documentation.check(row, saved("publishers"))
