"""In-memory company evidence. Each operation has its own scope and citation."""

import argparse
import json
from pathlib import Path

import duckdb
from patent_topics import HERE, key, load, topics

# Analytical buckets only. Do not equate a subsidiary with a legal parent.
FOCUS = {
    "Boeing": ["The Boeing Company"],
    "Airbus": [
        "Airbus Operations GmbH",
        "Airbus Operations SAS",
        "Airbus Operations (S.A.S.)",
        "Airbus Operations Limited",
        "Airbus Operations S.L.U.",
        "Airbus SAS",
        "Airbus (S.A.S.)",
        "Airbus S.A.S.",
    ],
    "Hexcel": ["Hexcel Composites Limited"],
}
TERMS = {
    "automated fiber placement": "layup",
    "autoclave curing": "curing",
    "robotic drilling": "drilling",
}


def site_edges(claims):
    edges = set()
    for claim in claims:
        firm = claim["company"]
        scope = claim["scope"]
        product = claim["product"]
        source = claim["source"]
        steps = claim["ordered_steps"]
        if not steps or not source.startswith("https://"):
            raise ValueError("Unattributed or empty claim")
        previous = None
        for step in steps:
            # Scope the event by product as well as site. A city alone cannot join lines.
            op = json.dumps([firm, scope, product, step], ensure_ascii=False)
            for relation, target in [
                ("company", firm),
                ("scope", scope),
                ("product", product),
                ("process", step),
            ]:
                edges.add((op, relation, target, source))
            if step in TERMS:
                edges.add((op, "topic", TERMS[step], source))
            if previous is not None:
                edges.add((previous, "precedes", op, source))
            elif "input" in claim:
                edges.add((op, "uses", claim["input"], source))
            previous = op
        if "destination" in claim:
            edges.add((op, "ships_to", claim["destination"], source))
    return sorted(edges)


def build(db, rows, claims):
    db.execute("""CREATE TEMP TABLE site_edges(operation VARCHAR,relation VARCHAR,
                target VARCHAR,source VARCHAR)""")
    db.executemany("INSERT INTO site_edges VALUES (?,?,?,?)", site_edges(claims))
    # Keep names local. Avoid expanding all CPC lists in Python.
    import pyarrow as pa

    records = pa.table(
        dict(
            applicant=[key(r[0]) for r in rows],
            filing=[r[1] for r in rows],
            subject=[topics(r[2] or "") for r in rows],
            subclass=[r[3] or None for r in rows],
        )
    )
    db.from_arrow(records).create("applications")
    db.execute("CREATE TEMP TABLE buckets(company VARCHAR,applicant VARCHAR PRIMARY KEY)")
    db.executemany(
        "INSERT INTO buckets VALUES (?,?)",
        sorted({(f, key(n)) for f, v in FOCUS.items() for n in v}),
    )
    db.execute("""
    CREATE TEMP VIEW filing_topics AS
      SELECT applicant,filing,unnest(subject) AS topic FROM applications WHERE applicant<>'';
    CREATE TEMP VIEW operations AS
      SELECT operation,source,
         max(target) FILTER(WHERE relation='company') AS company,
         max(target) FILTER(WHERE relation='scope') AS place,
         max(target) FILTER(WHERE relation='product') AS product,
         max(target) FILTER(WHERE relation='process') AS process,
         max(target) FILTER(WHERE relation='topic') AS topic
      FROM site_edges GROUP BY operation,source;
    CREATE TEMP VIEW review AS
      SELECT o.*,count(DISTINCT t.filing) AS mentions
      FROM operations o LEFT JOIN buckets b USING(company)
      LEFT JOIN filing_topics t ON t.applicant=b.applicant AND t.topic=o.topic
      GROUP BY ALL;
    CREATE TEMP VIEW shipments AS
      SELECT a.company,a.place AS origin,b.place AS destination,a.product AS material,
             b.product AS output,a.source AS sending,b.source AS receiving
      FROM operations a JOIN site_edges ship ON a.operation=ship.operation
      JOIN operations b ON a.company=b.company AND b.place=ship.target
      JOIN site_edges feed ON b.operation=feed.operation AND feed.target=a.product
      WHERE ship.relation='ships_to' AND feed.relation='uses';
    """)


def summary(db):
    def collect(sql):
        cur = db.execute(sql)
        return [dict(zip([d[0] for d in cur.description], r, strict=True)) for r in cur.fetchall()]

    return dict(
        coverage=collect("""SELECT count(*) AS filings,countif(applicant<>'') AS named,
           count(DISTINCT nullif(applicant,'')) AS name_keys,count(subclass) AS classified,
           countif(len(subject)>0 AND applicant<>'') AS tagged_named FROM applications"""),
        topics=collect("""SELECT topic,count(*) AS filings,count(DISTINCT applicant) AS names
           FROM filing_topics GROUP BY topic ORDER BY topic"""),
        pilot=collect("""SELECT company,count(*) AS filings,count(subclass) AS classified,
          countif(len(subject)>0) AS tagged FROM applications JOIN buckets USING(applicant)
          GROUP BY company ORDER BY company"""),
        reviewed=collect("""SELECT company,place,product,process,topic,mentions FROM review
          WHERE topic IS NOT NULL ORDER BY company,place,process"""),
        links=collect("SELECT * FROM shipments ORDER BY origin,destination,material"),
        graph=collect("""SELECT count(*) AS operations,count(DISTINCT place) AS scopes,
            count(DISTINCT process) AS processes FROM operations"""),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    claims = json.loads((HERE / "site-claims.json").read_text()) + json.loads(
        (HERE / "process-claims.json").read_text()
    )
    with duckdb.connect(config={"threads": 3, "max_temp_directory_size": "0B"}) as db:
        build(db, load(args.root), claims)
        result = summary(db)
    if args.check and result != json.loads((HERE / "capabilities.json").read_text()):
        raise SystemExit("Capabilities changed")
    print(json.dumps(result, indent=2))
