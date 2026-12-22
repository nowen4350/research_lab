"""Invented transactions exercise the exact matching and cross-period decision rules."""

import json
from contextlib import contextmanager

import duckdb
import pytest
from brand_read import HERE, RULES, chips, compare, freeze, mentions, scope

ID = "01234FAKE567"
OTHER = "98765FAKE432"


def row(
    award,
    text,
    *,
    buyer=ID,
    name="Fabricator",
    parent=None,
    raw=None,
    raw_parent=None,
    psc="7010",
    amount=1,
    day="2024-10-01",
):
    return (award, day, amount, buyer, psc, name, raw, parent, raw_parent, text)


@contextmanager
def sample(*records):
    with duckdb.connect() as db:
        db.execute("""CREATE TEMP TABLE annual (
            action_id VARCHAR, award VARCHAR, action_day DATE, amount INT, buyer VARCHAR,
            psc VARCHAR, recipient_name VARCHAR, recipient_name_raw VARCHAR,
            recipient_parent_name VARCHAR, recipient_parent_name_raw VARCHAR,
            transaction_description VARCHAR)""")
        db.executemany(
            "INSERT INTO annual VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(i, *r) for i, r in enumerate(records)],
        )
        yield db, scope(db, 2025)


def test_count_award_once_and_exclude_any_named_action():
    text = "Laptop\n  Lenovo"
    with sample(
        row("r", text),
        row("r", "Lenovo ThinkPad"),
        row("p", text),
        row("p", None, raw_parent="Lenovo Group"),
        row("s", text, raw="Lenovo"),
        row("t", text, parent="LENOVO"),
        row("u", text, name="Lenovo US"),
        row("v", text, name=None),
        row("w", "Lenovo server", name=None, raw="dealer", day="2025-03-31"),
        row("x", "Lenovo computer accessories"),
        row("y", "Lenovo"),
        row("z", None, name="LENOVO"),
    ) as (db, pop):
        assert pop["eligible_awards"] == 10
        counts, keys = mentions(db, "LENOVO")
        assert counts == dict(
            in_labels=5,
            mentioned=9,
            with_product=8,
            narrow=7,
            both=4,
            unnamed=1,
            additional_awards=2,
            additional_recipients=1,
        )
        assert keys == {("r", ID), ("w", ID)}


def test_unresolved_id_and_out_of_scope_actions():
    text = "Lenovo workstation"
    with sample(
        row("a", text, buyer=None),
        row("a", text),
        row("b", text, buyer="short"),
        row("c", text, buyer=OTHER),
        row("c", text),
        row("", text),
        row(None, text),
        row("d", text, psc="7E01"),
        row("d", text, amount=-1, name="Lenovo"),
        row("d", None, buyer=None, amount=0),
        row("e", text, day="2024-09-30"),
        row("f", text, day="2025-04-01"),
        row("g", text, psc="5810"),
    ) as (db, pop):
        assert pop["no_award_key"] == 2 and pop["unresolved_awards"] == 3
        assert pop["positive_actions"] == 8 and pop["eligible_awards"] == 1
        assert mentions(db, "LENOVO")[1] == {("d", ID)}


def test_controls_and_exclusions():
    phrases = [
        "a Lexmarker printer",
        "printer contract",
        "LEXMARK",
        "Lexmark printer or equal",
        "Lexmark printer or approved similar",
        "Lexmark printer toner",
        "NO Lexmark printer",
        "printer for use compatible with Lexmark",
        "printer service for Lexmark",
        "Lexmark MFP or equivalent",
        "refurbished printer Lexmark",
        "Lexmark replacement printer",
        "printer" + ("." * 71) + "Lexmark",
    ]
    with sample(
        *(row(str(i), phrase) for i, phrase in enumerate(phrases)),
        row("hit", "printer" + ("." * 70) + "Lexmark"),
        row("other", "DELL notebook"),
    ) as (db, _):
        assert mentions(db, "LEXMARK")[1] == {("hit", ID)}
        assert mentions(db, "DELL")[1] == {("other", ID)}
        assert not mentions(db, "NILBRANDX")[1]


def test_makers_scoped_at_row_level():
    with sample(
        row("a", "NXP", psc="5962"),
        row("a", "NXP chip", psc="5961"),
        row("b", "nxpzz", psc="5962"),
        row("b", "NXP"),
        row("c", None, psc="5998"),
        row("d", "analog devices", psc="5961"),
        row("e", "ON Semiconductor", psc="5900"),
    ) as (db, _):
        assert chips(db) == dict(
            awards=4, blank=1, mentioned=2, without_mark=2, share_without_mark=0.5
        )


def test_no_empty_check():
    with (
        pytest.raises(ValueError, match="No eligible awards"),
        sample(row("p", "dell laptop", amount=0)),
    ):
        pytest.fail("Should have stopped at the empty sample")


def test_prediction_and_controls():
    def window(*brands):
        return {name: {("a", ID)} if name in brands else set() for name in RULES}

    first = window("DELL", "LENOVO")
    assert compare(first, window("LEXMARK", "EPSON"))["prediction_met"] is False
    assert compare(first, window("LENOVO"))["prediction_met"] is None
    assert compare(first, window("LENOVO", "CANON", "NILBRANDX"))["prediction_met"] is None
    second = window("LENOVO", "CANON")
    second["LENOVO"] = {("b", ID), ("a", OTHER)}
    out = compare(first, second)
    assert out["prediction_met"] is True
    assert out["additional_overlap"]["LENOVO"] == {"award_keys": 1, "recipient_ids": 1}
    assert ID not in json.dumps(out)


def test_protocol():
    assert freeze() == json.loads((HERE / "brand-lock.json").read_bytes())


def test_replay_miniature_annual_export(tmp_path, monkeypatch):
    from zipfile import ZipFile

    from brand_read import AUGUST, file_digest, period

    folder = tmp_path / "industry" / "august"
    folder.mkdir(parents=True)
    test_zip = folder / "FY2025_097_Contracts_Full_20260806.zip"
    header = (
        "awarding_agency_code,action_date_fiscal_year,contract_award_unique_key,"
        "contract_transaction_unique_key,action_date,federal_action_obligation,"
        "recipient_uei,product_or_service_code,recipient_name,recipient_name_raw,"
        "recipient_parent_name,recipient_parent_name_raw,transaction_description\n"
    )
    with ZipFile(test_zip, "w") as z:
        z.writestr(
            "a.csv", header + f"097,2025,A,1,2025-03-31,10,{ID},7010,Shop,,,,LENOVO COMPUTER\n"
        )
        z.writestr(
            "b.csv", header + f"097,2025,B,2,2024-10-01,10,{ID},5962,Store,,,,LOTS OF THINGS\n"
        )
    with pytest.raises(ValueError, match="Changed FY2025 archive"):
        period(tmp_path, 2025)
    monkeypatch.setitem(AUGUST, 2025, (2, file_digest(test_zip)))
    data, leads = period(tmp_path, 2025)
    assert data["population"]["positive_actions"] == 2
    assert data["components"]["without_mark"] == 1
    assert leads["LENOVO"] == {("A", ID)}
    assert ID not in json.dumps(data)


def test_description_groups_are_within_code_and_across_recipients():
    from description_coverage import coverage

    data = [row(f"s{i}", "Part name", buyer=f"TEST{i:08d}", psc="5962") for i in range(5)]
    data.extend(
        [
            row("d", "Part name", psc="5961"),
            row("d", "abcdef 123456", psc="5961"),
            row("r", "Part name", psc="5961"),
            row("j", "Part name", psc="7010"),
            row("q", "state abc34!", psc="7010"),
            row("z", "Part name", psc="5962"),
            row("z", "PART6", psc="5962"),
        ]
    )
    with sample(*data) as (db, _):
        db.execute("ALTER TABLE annual ADD COLUMN psc_label VARCHAR DEFAULT 'part  NAME'")
        out = coverage(db)
        assert out["component"] == dict(
            awards=8, actions=10, label_only=6, shared_by_two=5, shared_by_five=5, any_mixed_token=1
        )
        assert out["other"] == dict(
            awards=2, actions=2, label_only=1, shared_by_two=0, shared_by_five=0, any_mixed_token=1
        )


def test_saved_nested_counts_and_decision():
    report = json.loads((HERE / "brand-results.json").read_bytes())
    leads = []
    assert set(report) == {"2025", "2026", "comparison"}
    for year in ("2025", "2026"):
        window = report[year]
        assert set(window["brands"]) == set(RULES)
        leads.append({b: set() for b in RULES})
        for b, counts in window["brands"].items():
            assert counts["mentioned"] >= counts["with_product"] >= counts["narrow"]
            assert counts["narrow"] == sum(
                counts[k] for k in ("unnamed", "both", "additional_awards")
            )
            assert counts["additional_recipients"] <= counts["additional_awards"]
            assert counts["in_labels"] >= counts["both"]
            if counts["additional_awards"]:
                leads[-1][b].add(("x", ID))
        chip = window["components"]
        assert chip["awards"] == chip["mentioned"] + chip["without_mark"] > 0
    assert report["comparison"]["prediction_met"] is compare(*leads)["prediction_met"]
