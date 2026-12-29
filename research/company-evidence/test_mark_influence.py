"""Run in-memory adversaries against the study SQL and validate real aggregate identities."""

import json
import subprocess
from pathlib import Path

import duckdb
import pytest
from mark_disclosures import company_rows
from mark_influence import REFERENCE, compare, metrics
from mark_inputs import HERE
from mark_records import chain, contract_pair, review_labels, same_address
from mark_recount import AFFILIATES, graph_totals, scratch_directory


def stage(db, name):
    db.execute((HERE / f"mark_{name}.sql").read_text())


@pytest.fixture(scope="module")
def sample():
    with duckdb.connect(config={"threads": 2}) as db:
        db.execute("""
            ATTACH ':memory:' AS tm;
            ATTACH ':memory:' AS reg;
            CREATE TABLE tm.case_file AS
             SELECT sn, mark AS mark_id_char,DATE '2020-02-01' AS filing_dt,
              DATE '2021-01-01' AS registration_dt,
              IF(sn='4',DATE '2024-11-02',NULL) AS cancel_dt,NULL::DATE AS abandon_dt
             FROM (VALUES ('1','LUMA'),('2','LUMA X'),('3','ORBIT'),('4','ENDED'),
              ('5','LUMA'),('6','PERFECT'),('7','SEA GLASS'),('8','OLD MARK')) t(sn,mark);
            ALTER TABLE tm.case_file RENAME sn TO serial_no;
            CREATE TABLE tm.owner AS SELECT serial_no,own_type_cd,own_entity_cd,
             co own_nalty_country_cd,
             addr own_addr_country_cd, 'DE' own_nalty_state_cd,own_name FROM (VALUES
              ('1','10','99','CN','CN','Luma Inc'),('1','30','99','CN','CN','Luma Inc'),
              ('2','30','03','CN','CN','Luma Inc'),('3','30','03','CN','CN','Luma Inc'),
              ('4','30','03','CN','CN','Luma Inc'),('5','10','99','JP','JP','Luma Inc'),
              ('5','30','99','JP','JP','Luma Inc'),('6','10','03','CN','HK','Other Inc'),
              ('7','30','03','HK','HK','Other Inc'),('8','30','03','US','US','Seller LLC'),
              ('8','31','03','CN','CN','Other Inc'),('8','31','01','CN','CN','Person'))
              t(serial_no,own_type_cd,own_entity_cd,co,addr,own_name);
            CREATE TABLE raw_case_file AS
              SELECT serial_no,'sample counsel' attorney_name FROM tm.case_file;
            CREATE TABLE raw_correspondent AS
             SELECT serial_no,'10 Example Way' cor_addr_2,'Example 00001' cor_addr_3,
              'United States' cor_addr_4,NULL::VARCHAR cor_addr_5 FROM raw_case_file;
            CREATE TABLE tm.classification AS SELECT serial_no,1 class_seq,'009' primary_cd
             FROM raw_case_file;
            CREATE TABLE events(sn VARCHAR,event_cd VARCHAR,event_dt DATE,serial_no VARCHAR);
            CREATE TABLE old_nodes(source VARCHAR,kind VARCHAR,label VARCHAR);
            CREATE TABLE reg.lei2 AS SELECT lei,co AS jurisdiction,label AS legal_name,
             NULL::VARCHAR transliteration,NULL::VARCHAR other_name,'ACTIVE' entity_status
             FROM (VALUES ('1','CN','Luma, Inc.'),('2','JP','Luma Inc'),('3','CN','Other, Inc.'),
                     ('4','CN','Other Inc'),('5','HK','Other Inc')) u(lei,co,label);
            CREATE TABLE reg.rr AS SELECT '1' start_id, '2' end_id,'LEI' start_type,
              'LEI' end_type,'IS_ULTIMATELY_CONSOLIDATED_BY' relationship_type,
              'ACTIVE' relationship_status,'PUBLISHED' registration_status;
            CREATE TABLE periods AS SELECT '1' child_id,'2' parent_id,
              'IS_ULTIMATELY_CONSOLIDATED_BY' kind,'ACTIVE' status_code,'PUBLISHED' published,
              DATE '2020-01-01' since,NULL::DATE until_date;
            CREATE TABLE prime AS SELECT 'Seller LLC' label, 'Seller LLC' raw_label,
              'SEA' dba,'GLASS' parent,'GLASS' raw_parent, NULL::VARCHAR parent_id,'USA' country,
              'NV' state, 2025 fy,DATE '2024-11-02' AS day, * FROM (VALUES
               ('a','a1','AAAAAAAAAAAA',10,'Luma X only'),
               ('b','b1','AAAAAAAAAAAA',10,'LUMA, ORBIT. SEA-GLASS!'),
               ('b','b2','AAAAAAAAAAAA',10,'ORBIT again'),
               ('c','c1','AAAAAAAAAAAA',10,'LUMAX ORBITAL ENDED'),
               ('d','d1','AAAAAAAAAAAA',10,'ORBIT'),
               ('d','d2','BBBBBBBBBBBB',10,'Luma'),
               ('e','e1','invalid',1,'ORBIT'),
               ('f','f1','AAAAAAAAAAAA',0,'ORBIT'),
               ('g','g1','AAAAAAAAAAAA',1,'SEA blue GLASS'))
             v(award,action_id,seller,amount,wording);
            CREATE TABLE sub AS SELECT *,action_id AS report FROM prime WHERE false;
        """)
        for step in ("frame", "peers", "spend", "compare"):
            stage(db, step)
        yield db


def test_keep_ambiguous_aliases_out(sample):
    assert sample.execute(
        "SELECT co,lei FROM directory WHERE k='OTHERINC' ORDER BY 1"
    ).fetchall() == [("CN", None), ("HK", "5")]
    assert sample.execute("SELECT lei FROM directory WHERE co='CN' AND k='LUMAINC'").fetchone() == (
        "1",
    )


def test_address_disagreement_and_individual(sample):
    assert sample.execute("SELECT count(*) FROM roles WHERE sn='6' OR k='PERSON'").fetchone() == (
        0,
    )
    assert sample.execute("SELECT DISTINCT co FROM roles WHERE sn='7'").fetchone() == ("HK",)


def test_signs_are_whole_and_contiguous(sample):
    assert sample.execute("SELECT mark FROM mentions WHERE award IN ('c','g')").fetchall() == [
        ("ENDED",)
    ]
    assert sample.execute(
        "SELECT DISTINCT mark FROM mentions WHERE award='b' ORDER BY 1"
    ).fetchall() == [("LUMA",), ("ORBIT",), ("SEA GLASS",)]


def test_exclude_boundary_and_unstable_recipients(sample):
    assert sample.execute("SELECT DISTINCT award FROM named ORDER BY 1").fetchall() == [
        ("a",),
        ("b",),
    ]
    assert sample.execute(
        "SELECT count(*) FROM mentions WHERE award IN ('d','e','f')"
    ).fetchone() == (0,)
    assert sample.execute(
        "SELECT count(*) FROM named WHERE mark='ORBIT' AND award='b'"
    ).fetchone() == (1,)


def test_reject_nested_double_and_cross_field_name(sample):
    assert sample.execute("SELECT award,first_mark,second_mark FROM doubles").fetchall() == [
        ("b", "LUMA", "ORBIT")
    ]
    assert not sample.execute("SELECT * FROM simple WHERE mark='SEA GLASS'").fetchall()


def test_pairing_and_shared_office_do_not_establish_identity(sample):
    assert sample.execute(
        "SELECT arm,spellings,offices,lawyers FROM paired_flags ORDER BY arm"
    ).fetchall() == [("CN", 2, 2, 2), ("peer", 2, 2, 2)]
    assert sample.execute("SELECT count(*) FROM cross_pairs").fetchone() == (0,)


def test_later_owner_does_not_need_an_asgn_event(sample):
    assert sample.execute("SELECT DISTINCT co,us_key FROM handovers").fetchall() == [
        ("CN", "SELLERLLC")
    ]
    assert not sample.execute("FROM dates").fetchall()


def test_review_rejects_duplicate_label():
    with duckdb.connect() as db:
        db.execute("""CREATE TABLE shortlist AS SELECT 'A' mark,'a' award;
            CREATE TABLE distinctive AS SELECT 'B' mark,'b' award""")
        rows = [
            dict(screen=s, mark=m, award=m.lower(), verdict="fit", reason="fixture")
            for s, m in [("indirect", "A"), ("direct", "B")]
        ]
        assert len(review_labels(db, rows)) == 2
        with pytest.raises(ValueError, match="coverage"):
            review_labels(db, [rows[0], rows[0]])


def test_reject_parent_cycle_and_minority():
    records = {"1": ["1", "KION GROUP AG"], "2": ["2", "X", "", "", "", "100.00%", "1"]}
    assert chain(records, "2") == ["2", "1"]
    records["2"][6] = "2"
    with pytest.raises(ValueError, match="cyclic"):
        chain(records, "2")
    records["2"][5:] = ["46.50%", "1"]
    with pytest.raises(ValueError, match="partial"):
        chain(records, "2")


def test_address_checks_more_than_state():
    record = {
        "recipient": {
            "recipient_name": "Example Ltd",
            "location": {
                "address_line1": "111 FICTITIOUS DR",
                "city_name": "Example",
                "state_code": "NV",
                "zip5": "00001",
            },
        }
    }
    with duckdb.connect() as db:
        db.execute((HERE / "mark_frame.sql").read_text().split(";")[0])
        db.execute("""CREATE TABLE raw_owner AS
           SELECT unnest(['88636062','88636073']) serial_no,'30' own_type_cd,
           'Example Ltd.' own_name,'EXAMPLE' own_addr_city,'NV' own_addr_state_cd,
           '00001-0001' own_addr_postal,'111 Fictitious Drive' own_addr_1""")
        same_address(db, record)
        record["recipient"]["location"]["zip5"] = "00002"
        with pytest.raises(ValueError):
            same_address(db, record)


def test_no_empty_check():
    with duckdb.connect() as db:
        with pytest.raises(ValueError):
            metrics(db, "")
        with pytest.raises(ValueError):
            metrics(db, "-- @bad\n SELECT 1 WHERE false")
    with pytest.raises(ValueError):
        compare({}, {})


def test_private_paths_ignored(tmp_path):
    # A release is extracted without its Git index. Test that tree's own ignore rules.
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    paths = [
        f".local/mark-influence/v1/{f}"
        for f in ("web/review.json", "web/can1.pdf", "replay/study.duckdb", "RUN.md")
    ]
    ignored = subprocess.run(
        ["git", "check-ignore", *paths],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    assert ignored.stdout.splitlines() == paths


def test_real_population_and_denominators():
    data = json.loads(REFERENCE.read_text())
    (source,) = data["source"]
    assert source["cases"] == source["serials"] == 14_456_825
    assert source["owner_rows"] == 33_297_154 and not source["missing_cases"]
    arms = data["peers"]
    assert {r["arm"] for r in arms} == {"CN", "peer"}
    assert all(r["pairs"] == r["keys"] == 36_647 for r in arms)
    assert sum(r["pairs"] for r in data["review"]) == 105


def test_real_pairs_exclude_short_and_shared_signs_together():
    data = json.loads(REFERENCE.read_text())
    stricter = {r["arm"]: r for r in data["sensitivity"]}
    assert stricter["CN"]["pairs"] == stricter["peer"]["pairs"] == 22_199
    assert [stricter[k]["text_only"] for k in ("CN", "peer")] == [80, 313]
    for r in data["peers"]:
        assert 0 < stricter[r["arm"]]["in_text"] < r["in_text"]


def test_wrong_contract_recipient():
    order = {
        "parent_award": {"generated_unique_award_id": "x", "piid": "a"},
        "recipient": {"recipient_uei": "one"},
        "latest_transaction_contract_data": {"number_of_offers_received": None},
    }
    vehicle = {
        **order["parent_award"],
        "recipient": {"recipient_uei": "two"},
        "period_of_performance": {},
        "latest_transaction_contract_data": {},
    }
    with pytest.raises(ValueError, match="underlying contract"):
        contract_pair(order, vehicle)


def test_real_order_and_contract_competition_are_separate():
    data = json.loads(REFERENCE.read_text())
    first, second, router = data["competition"]
    assert first["vehicle"] != second["vehicle"]
    for row in (first, second):
        assert row["single"] and row["vehicle_offers"] == 2
        assert row["order_offers"] is None
    assert not router["single"] and router["order_offers"] == router["vehicle_offers"] == 29


def test_real_controls():
    data = json.loads(REFERENCE.read_text())
    d = {r["mark"]: r for r in data["checks"]}
    assert d["DELL"]["awards"] > d["DELL"]["label_sign"] > 0
    assert not data["funnels"][0]["sentinels"]
    assert d["QUECTEL"]["awards"] == 1 and not d["QUECTEL"]["holder_key"]
    assert {r["era"]: r["actions"] for r in data["expired"]} == {
        "during": 77,
        "boundary_or_before": 2,
        "after": 104,
    }
    assert next(r for r in data["dji"] if r["origin"] == "DJI")["co_mentions"] == 0


def test_real_documents():
    data = json.loads(REFERENCE.read_text())
    (actual,) = data["document_checks"]
    assert actual["single_actions"] == 16 and actual["sub_reports"] == 39
    assert data["dematic_options"][0]["within_window"] == "3554217.76"
    assert data["device"][0]["label_after"] == 19 and data["device"][0]["code_hits"] == 0
    manifest = json.loads(Path(HERE / "mark_evidence.json").read_text())
    assert actual["objects"] == len(manifest["documents"]) + 1


def test_issuer_rows_end_at_notes_and_fail_on_drift():
    table = (
        "直接 间接\nTest Inc. 1,000.00 US US display - 100.00% acquired\n"
        "在子公司的持股比例不同于表决权比例的说明：\nOther Inc. 1,456.00"
    )
    assert list(company_rows(table)) == ["Test Inc."]
    with pytest.raises(ValueError, match="capital"):
        list(company_rows(table.replace("1,000.00", "missing")))
    with pytest.raises(ValueError, match="header"):
        list(company_rows("no headings"))


def test_real_parent_labels_can_drift_without_an_id_change():
    data = json.loads(REFERENCE.read_text())
    old = {x["k"]: x for x in data["vintage"]}
    dill = old["DILLAIRCONTROLSPRODUCTSLLC"]
    assert dill["actions"] == dill["ids"] == dill["raw_names"] == 34
    assert not dill["names"] and not dill["self_id"]
    dematic = old["DEMATICCORP"]
    assert dematic["matched"] == dematic["ids"] == dematic["names"] == 25
    assert dematic["self_id"] == 11
    assert all(x["amount_origin"] == x["actions"] for x in old.values())


def test_real_shared_buyer_does_not_merge_sellers():
    data = json.loads(REFERENCE.read_text())
    doc = data["sunward"][0]
    assert (doc["keys"], doc["ids"], doc["explicit"]) == (2, 2, 1)
    by_series = {r["series"]: r for r in data["channel"]}
    av = by_series["aircraft"]
    assert av["reports"] == av["blank"] == av["pairs"] == 12
    assert av["awards"] == doc["primes"] == 5
    assert data["siblings"][0]["listings"] == 4
    assert by_series["pre_acquisition"]["reports"] == 21
    assert by_series["pre_acquisition"]["pairs"] == 1


def test_real_wire_and_starters_are_different():
    data = json.loads(REFERENCE.read_text())
    goods = {r["sn"]: (r["starter"], r["cable"]) for r in data["goods"]}
    assert goods["73160681"] == (False, True)
    assert goods["77846905"] == goods["98510171"] == (True, False)
    s = next(r for r in data["channel"] if r["series"] == "starters")
    assert s["reports"] == data["starters"][0]["prime_id"] == s["pairs"] == 211
    assert s["buyer_numbers"] < s["pairs"]


def test_report_counts_do_not_measure_how_many_suppliers_the_parent_search_finds():
    rows = json.loads(REFERENCE.read_text())["network_affiliates"]
    found = {row["k"] for row in rows if row["parent_hit"]}
    assert found == {"PLANARSYSTEMSINC", "PRESTOLITEELECTRICINC"}
    assert all(row["parent_hit"] in (0, row["reports"]) for row in rows)
    assert sum(row["buyers"] for row in rows if row["parent_hit"]) == 5
    assert sum(row["buyers"] for row in rows if not row["parent_hit"]) == 2
    rest = [row for row in rows if row["k"] != "PRESTOLITEELECTRICINC"]
    assert sum(row["reports"] for row in rest) == 5
    assert sum(row["parent_hit"] for row in rest) == 2


def test_real_graph_supplement_is_disjoint():
    data = json.loads(REFERENCE.read_text())
    assert data["network_edges"] == json.loads((HERE / "network.json").read_text())["edges"]
    records = data["network_affiliates"]
    assert len(records) == 4
    assert sum(r["reports"] for r in records) == sum(r["positives"] for r in records) == 57
    assert all(r["overlap"] == r["name_hit"] == 0 for r in records)
    assert sum(r["parent_hit"] for r in records) == 54
    scopes = {r["scope"]: r for r in data["network_removal"]}
    assert scopes["country"]["lost_edges"] == 5
    assert scopes["affiliates"]["lost_edges"] == 7
    assert scopes["both"]["lost_edges"] == 12
    assert scopes["both"]["affected_primes"] == 9
    assert not any(r["isolated_primes"] for r in scopes.values())


def test_recount_creates_private_scratch_in_a_fresh_checkout(tmp_path, monkeypatch):
    monkeypatch.setattr("mark_recount.HERE", tmp_path / "research" / "company-evidence")
    base = tmp_path / ".local/mark-influence/v1"
    assert not base.exists()
    for _ in range(2):
        with scratch_directory() as name:
            path = Path(name)
            assert path.parent == base
            assert path.stat().st_mode & 0o077 == 0
            (path / "test").write_bytes(b"record")
        assert not path.exists()


def test_recount_collapses_repeats_and_rejects_two_ids():
    rows = [
        dict(
            prime_awardee_uei="X" * 12,
            subawardee_uei=str(i) * 12,
            subawardee_country_code="USA",
            subawardee_name=name,
        )
        for i, name in enumerate(sorted(AFFILIATES))
    ]
    repeat = dict(rows[0])
    # An unrelated self-link cannot replace the buyer's lost external supplier.
    self_link = dict(rows[0], subawardee_uei="X" * 12, subawardee_name="Buyer")
    assert graph_totals([*rows, repeat, self_link]) == [5, 5, 0, 4, 1, 1]
    repeat["subawardee_uei"] = "Y" * 12
    with pytest.raises(ValueError, match="Affiliate IDs"):
        graph_totals([*rows, repeat])


def test_real_operating_id_and_raw_option_fields():
    data = json.loads(REFERENCE.read_text())
    (operator,) = data["operator"]
    assert (operator["ids"], operator["registrations"], operator["reports"]) == (1, 2, 211)
    assert (operator["other_ids"], operator["excluded"]) == (2, 20)
    earlier, later = data["option_fields"]
    assert earlier["kion"] and not earlier["self"]
    assert later["self"] and not later["kion"]
    assert earlier["same_raw"] and later["same_raw"]
    (timing,) = data["title_timing"]
    assert timing["reports"] == 6 and not timing["after_registration"]
