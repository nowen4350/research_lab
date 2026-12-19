"""Derive topic and interval tables from already checked native PubMed files."""

from data.marts import attach

FILES = {"stats": "full.duckdb", "biliary": "cholangiocarcinoma.duckdb"}


def metadata(db, source, topic):
    attach(db, source / "native" / FILES[topic], "source")
    if topic == "stats":
        query = """
            SELECT id AS snapshot, sha256(study_recipe) AS study_path_sha256,
                   recipe AS intervals_sha256, pairs
            FROM source.snapshot JOIN source.interval_cache ON id = snapshot_id
            WHERE has_studies AND pairs = (SELECT count(*) FROM source.reported_intervals)
        """
    else:
        query = "SELECT id AS snapshot, recipe_sha256 AS topic_sha256 FROM source.snapshot"
    result = db.sql(query)
    rows = result.fetchall()
    if len(rows) != 1 or not all(rows[0]):
        raise ValueError(f"Missing or inconsistent snapshot for {topic}")
    return dict(zip(result.columns, rows[0], strict=True))


def register(db, source, inputs):
    if metadata(db, source, inputs["topic"]) != inputs["snapshot"]:
        raise ValueError("Changed PubMed snapshot or recipe")
