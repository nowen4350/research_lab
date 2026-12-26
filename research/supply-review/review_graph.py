"""A local, read-only investigation graph. The public report retains aggregate findings only."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from chain_views import HERE, results, single
from forms_review import rules
from ledger_inputs import file_digest, sources
from offer_models import digest
from prior_agreements import FILES as BASES
from source_checks import exhibits
from waivers import FILES

GRAPH = {
    "contracts": "awards",
    "offices": "order_requests",
    "agreements": "agreements",
    "vehicle_review": "vehicle_review",
    "traced": "traced",
    "mentions": "mentions",
    "sub_paths": "sub_paths",
    "eligible_paths": "checked_paths",
    "sub_mentions": "sub_mentions",
    "pair_review": "pair_review",
    "prompts": "prompts",
    "minerals_map": "minerals_map",
    "uses": "uses",
    "flows": "compatible",
    "by_form": "by_form",
    "common_roles": "verified_overlap",
    "waivers": "waivers",
    "waiver_links": "waiver_links",
    "recurrence": "recurrence",
    "comparison": "comparison",
    "same_word": "same_word",
    "same_description": "same_description",
}


def recipe():
    # The graph can be rebuilt from the listed data and the study sources.
    paths = [
        p for p in HERE.iterdir() if p.suffix in {".py", ".sql"} and not p.name.startswith("test_")
    ]
    paths += [
        HERE.parents[1] / "data/collections/build.py",
        HERE.parents[1] / "data/collections/catalog.py",
        HERE.parents[1] / "data/evidence.py",
        HERE / "base-files.json",
        HERE / "exhibits.json",
        HERE / "waivers.json",
        HERE / "matches.json",
        HERE / "forms.json",
        HERE.parent / "continuity/series.json",
        HERE.parent / "continuity/materials.json",
        HERE.parent / "production-graph/treasury_inputs.py",
        HERE.parent / "reallocation/trade_tape.py",
    ]
    return {
        "files": {str(p.relative_to(HERE.parents[1])): file_digest(p) for p in paths},
        "sources": {k: v["sha256"] for k, v in (sources() | exhibits() | FILES | BASES).items()},
        "duckdb": duckdb.__version__,
    }


def graph_name(root, year):
    return root / "graphs" / digest(recipe()) / f"FY{year}.duckdb"


def record_forms(db, labels):
    db.execute("""CREATE OR REPLACE TEMP TABLE mapping(
        item VARCHAR,material VARCHAR,scope VARCHAR,code VARCHAR)""")
    db.executemany(
        "INSERT INTO mapping VALUES (?,?,?,?)",
        [
            (item, material, scope, code)
            for item, (_, material, scope, codes) in rules().items()
            for code in codes or [None]
        ],
    )
    db.execute("""CREATE OR REPLACE TEMP TABLE classified(
        action_id VARCHAR,award VARCHAR,uei VARCHAR,item VARCHAR,classification VARCHAR,
        origin VARCHAR,change VARCHAR,signed_day DATE,office VARCHAR)""")
    db.executemany(
        "INSERT INTO classified VALUES (?,?,?,?,?,?,?,?,?)",
        [
            (
                r["action_id"],
                r["award"],
                r["uei"],
                k if k in rules() else None,
                k,
                r["origin"],
                r["modification"],
                r["signed_day"],
                "SP8000",
            )
            for k, rows in labels.items()
            for r in rows
        ],
    )
    db.execute("""CREATE OR REPLACE TEMP TABLE order_requests AS
         SELECT r.award, r.action_id, r.office,r.solicitation
         FROM current_actions r SEMI JOIN classified c USING(award,action_id)
         WHERE nullif(r.solicitation,'') IS NOT NULL""")
    db.execute("""CREATE OR REPLACE TEMP TABLE entities AS
       SELECT DISTINCT uei,label,'prime' AS role FROM current_actions
         WHERE obligation>0 AND valid_uei(uei) AND in_scope(psc,industry)
       UNION ALL
       SELECT DISTINCT uei,label,'sub' AS role FROM sub_actions
         WHERE obligation>0 AND valid_uei(uei)""")


def write_graph(db, root, year, labels, *, snapshot=None):
    if snapshot:
        target, receipts = snapshot
    else:
        target, receipts = graph_name(root, year), recipe()["sources"]
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if target.exists():
        # Reuse a verified graph for this exact recipe. Never update a prior file in place.
        with open_file(target) as graph:
            return dict(graph.execute("SELECT relation,n FROM edge_counts").fetchall())
    record_forms(db, labels)
    tables = GRAPH | {
        "crosswalk": "mapping",
        "purchase_forms": "classified",
        "entities": "entities",
    }
    with TemporaryDirectory(dir=target.parent) as td:
        out = Path(td) / "view.duckdb"
        db.execute("ATTACH ? AS snapshot", [str(out)])
        try:
            for name, view in tables.items():
                db.execute(f"CREATE TABLE snapshot.{name} AS FROM {view}")
            db.execute("CREATE TABLE snapshot.source_digests(name VARCHAR,sha256 VARCHAR)")
            db.executemany(
                "INSERT INTO snapshot.source_digests VALUES (?,?)",
                list(receipts.items()),
            )
        finally:
            db.execute("DETACH snapshot")
        with duckdb.connect(str(out), config={"threads": 4, "memory_limit": "6GB"}) as graph:
            graph.execute((HERE / "graph.sql").read_text())
            graph.execute((HERE / "referrals.sql").read_text())
            graph.execute(
                "CREATE TABLE edge_counts AS "
                "SELECT relation,count(*) AS n FROM edges GROUP BY relation"
            )
            counts = dict(graph.execute("SELECT relation,n FROM edge_counts").fetchall())
            if not counts.get("reported recipient") or not counts.get("reports subcontract"):
                raise ValueError("Empty graph")
        checksum = file_digest(out)
        out.rename(target)
        target.with_suffix(".sha256").write_text(checksum + "\n")
    return counts


def open_graph(root, year):
    return open_file(graph_name(root, year))


def verified(target):
    if not target.is_file():
        raise ValueError("Build the private graph for this recipe first")
    if file_digest(target) != target.with_suffix(".sha256").read_text().strip():
        raise ValueError("Changed graph")
    return target


def open_file(target):
    return duckdb.connect(str(verified(target)), read_only=True)


def retention(db, root, year):
    previous = verified(graph_name(root, year - 1))
    db.execute("ATTACH ? AS old (READ_ONLY)", [str(previous)])
    try:
        return single(db, (HERE / "overlap.sql").read_text())
    finally:
        db.execute("DETACH old")


def adjacent(db, node, limit):
    if not re.fullmatch(r"[a-z]+:.+", node) or not 1 <= limit <= 100:
        raise ValueError("Use a typed ID and limit between 1 and 100")
    found = results(
        db,
        """SELECT *,count(*) OVER () AS matches FROM edges
              WHERE src=? OR dst=? ORDER BY relation,src,dst,evidence LIMIT ?""",
        [node, node, limit],
    )
    if not found:
        raise ValueError("No edges for this identifier")
    return found
