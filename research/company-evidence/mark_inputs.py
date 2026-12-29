"""Private projections of the frozen Defense archives. Never fetch or edit a collection."""

import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile

from data.collections import cache, trademarks

HERE = Path(__file__).resolve().parent
GRAPH = HERE.parent / "production-graph"
sys.path.extend([str(GRAPH), str(HERE.parent / "material-paths")])

from treasury_inputs import file_digest, ingest, source_lock, verified_years  # noqa: E402
from vintages import AUGUST  # noqa: E402

PRIME = """
  action_date_fiscal_year::INT AS fy, action_date::DATE AS day,
  contract_award_unique_key AS award, contract_transaction_unique_key AS action_id,
  award_id_piid AS piid, federal_action_obligation::DECIMAL(24,2) AS amount,
  funding_agency_code AS fund, awarding_sub_agency_name AS agency,
  product_or_service_code AS psc, recipient_uei AS seller, cage_code AS cage,
  recipient_country_code AS country, recipient_state_code AS state,
  country_of_product_or_service_origin_code AS origin, recipient_name AS label,
  recipient_name_raw AS raw_label, recipient_doing_business_as_name AS dba,
  recipient_parent_name AS parent, recipient_parent_name_raw AS raw_parent,
  recipient_parent_uei AS parent_id, transaction_description AS wording,
  prime_award_base_transaction_description AS base_wording
"""

SUB = """
  subaward_action_date_fiscal_year::INT AS fy, subaward_action_date::DATE AS day,
  prime_award_unique_key AS award, prime_award_piid AS piid,
  subaward_sam_report_id AS report, subaward_number AS subnumber,
  subaward_amount::DECIMAL(24,2) AS amount, prime_award_funding_agency_code AS fund,
  prime_award_awarding_sub_agency_name AS agency,
  prime_awardee_uei AS buyer, prime_awardee_name AS buyer_name,
  subawardee_uei AS seller, subawardee_duns AS duns, subawardee_name AS label,
  subawardee_dba_name AS dba, subawardee_parent_name AS parent,
  subawardee_parent_uei AS parent_id, subawardee_country_code AS country,
  subawardee_state_code AS state, subaward_primary_place_of_performance_country_code AS site,
  subaward_description AS wording
"""


def archives(root):
    lock = source_lock("contracts")
    path = cache.verified_files(root / "source-cache", lock)["contracts"]
    yield "prime", 2025, path, lock["counts"]["contracts"]
    count, expected = AUGUST[2026]
    path = root / "industry/august/FY2026_097_Contracts_Full_20260806.zip"
    if file_digest(path) != expected:
        raise ValueError("Wrong August 2026 archive")
    yield "prime", 2026, path, count
    for year, path, count in verified_years(root, json.loads((GRAPH / "years.json").read_bytes())):
        yield "sub", year, path, count


def spending(db, root, scratch):
    for kind, year, path, count in archives(root):
        prefix, date = (
            ("", "action_date") if kind == "prime" else ("prime_award_", "subaward_action_date")
        )
        ingest(
            db,
            path,
            "staging",
            PRIME if kind == "prime" else SUB,
            count,
            f"""{prefix}awarding_agency_code='097' AND {date}_fiscal_year='{year}'
                   AND {date}::DATE BETWEEN '{year - 1}-10-01' AND '{year}-09-30'""",
            scratch=scratch,
        )
        op = (
            "CREATE TABLE {} AS"
            if year == (2025 if kind == "prime" else 2011)
            else "INSERT INTO {}"
        )
        db.execute(op.format(kind) + " SELECT * FROM staging")
        db.execute("DROP TABLE staging")
    # Compare the same FY2025 transactions across the two source snapshots.
    # Do not add these observations to either procurement denominator.
    count, expected = AUGUST[2025]
    path = root / "industry/august/FY2025_097_Contracts_Full_20260806.zip"
    if file_digest(path) != expected:
        raise ValueError("Wrong August 2026 snapshot of FY2025")
    ingest(
        db,
        path,
        "old",
        """contract_transaction_unique_key AS action_id, contract_award_unique_key AS award,
           recipient_uei AS seller, recipient_name AS label, recipient_parent_uei AS parent_id,
           recipient_parent_name AS parent, recipient_parent_name_raw AS raw_parent,
           federal_action_obligation::DECIMAL(24,2) AS amount,
           country_of_product_or_service_origin_code AS origin""",
        count,
        "awarding_agency_code='097' AND action_date_fiscal_year='2025'",
        scratch=scratch,
    )


def parts(root, scratch, names):
    """Extract only specified allowlisted shards. Validate each against both manifests."""
    lock = source_lock("trademarks")
    for pack, path in cache.verified_files(root / "source-cache", lock).items():
        with ZipFile(path) as z:
            if z.namelist() != trademarks.members(pack):
                raise ValueError("Unexpected trademark shard list")
            for member in z.namelist():
                name = member.split("/")[1]
                if name not in names:
                    continue
                out = scratch / (name + "_" + Path(member).name)
                with z.open(member) as src, out.open("xb") as dst:
                    shutil.copyfileobj(src, dst, 4 << 20)
                if file_digest(out) != trademarks.PARTS[member]["sha256"]:
                    raise ValueError("Unexpected trademark part")
                yield name, out


def nodes():
    for name in ("graph", "robot-parts"):
        for a, _, b, *_ in json.loads((GRAPH / (name + ".json")).read_bytes())["edges"]:
            for node in (a, b):
                kind, _, label = node.partition(":")
                if kind in ("company", "part", "design", "board"):
                    yield name, kind, label
    for name in ("leverage/relationships", "trade-stop/routes"):
        records = json.loads((HERE.parent / (name + ".json")).read_bytes())
        for label in records["entities"].values():
            yield name, "entity", label


def collections(db, root, scratch):
    import history
    import history_files
    from parent_check import period_columns

    base = root / "source-cache"
    for name, alias in (
        ("trademarks", "tm"),
        ("gleif", "reg"),
        ("device-registry", "dev"),
        ("gudid", "di"),
    ):
        cache.attach(db, base, source_lock(name), alias)
    lock = source_lock("gleif")
    ingest(
        db,
        cache.verified_files(base, lock)["rr"],
        "periods",
        period_columns(),
        lock["counts"]["rr"],
        "TRUE",
        scratch=scratch,
    )
    db.execute("CREATE TEMP TABLE old_nodes(source VARCHAR,kind VARCHAR,label VARCHAR)")
    db.executemany("INSERT INTO old_nodes VALUES (?,?,?)", sorted(set(nodes())))
    history.project(db, history_files.files(root / "patents-history"), base)
    dates(db)
    raw_views(db, parts(root, scratch, {"case_file", "owner", "event", "correspondent"}))


def dates(db):
    (row,) = [
        r
        for r in json.loads((GRAPH / "periods.json").read_text())
        if r["company"] == "Lexmark International, Inc."
    ]
    db.execute(
        "CREATE TEMP TABLE ownership_window AS SELECT ?::DATE opened, ?::DATE closed",
        [row["opening"], row["closing"]],
    )


def raw_views(db, files):
    paths = {}
    for name, path in files:
        paths.setdefault(name, []).append(str(path))
    for name, alias in (
        ("case_file", "raw_case_file"),
        ("event", "events"),
        ("correspondent", "raw_correspondent"),
        ("owner", "raw_owner"),
    ):
        view = db.read_parquet(paths[name])
        if view.count("*").fetchall()[0][0] != trademarks.ROWS[name]:
            raise ValueError("Incomplete trademark archive: " + name)
        db.register(alias, view)
