"""Select five papers under one ordering and flag possible trial reuse."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import duckdb
from expand import SNAPSHOT, TOPICS, WORD, digest

TRIAL = re.compile(r"\bNCT[0-9]{8}\b", re.I)


def order(row, fields, docs):
    terms = set.union(*fields)

    def key(pmid):
        title, body = docs[pmid]
        a = set(WORD.findall(title.lower()))
        combined = a | set(WORD.findall(body.lower()))
        return (-sum(s <= combined for s in fields), -len(a & terms), -len(combined & terms), pmid)

    selected = {}
    for mode in ("text", "references"):
        ids = sorted(row[mode], key=key)[:5]
        trials = Counter(
            t.upper() for p in ids for t in set(TRIAL.findall(" ".join(docs[p]).upper()))
        )
        selected[mode] = dict(
            ids=ids, mentions=trials.total(), repeated=sum(t > 1 for t in trials.values())
        )
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    data = (args.folder / "rankings.json").read_bytes()
    lists = json.loads(data)
    topics = (args.folder / "topics.xml").read_bytes()
    if digest(topics) != TOPICS:
        raise ValueError("Unexpected topics")
    candidates = sorted(
        {p for row in lists.values() for mode in ("text", "references") for p in row[mode]}
    )
    with duckdb.connect(
        str(args.database), read_only=True, config={"threads": 2, "memory_limit": "3GB"}
    ) as db:
        if db.execute("SELECT id FROM snapshot").fetchone()[0] != SNAPSHOT:
            raise ValueError("Unexpected snapshot")
        rows = db.execute(
            """
            SELECT pmid,coalesce(title,''),coalesce(abstract,'') FROM articles
            SEMI JOIN (SELECT unnest(?) AS pmid) x USING(pmid)
        """,
            [candidates],
        ).fetchall()
    docs = {p: (a, b) for p, a, b in rows}
    out = {}
    for item in ElementTree.fromstring(topics):
        t = str(int(item.attrib["number"]))
        fields = [
            set(WORD.findall(item.findtext(k).lower())) for k in ("disease", "gene", "treatment")
        ]
        out[t] = order(lists[t], fields, docs)
    ranked = json.dumps(out, sort_keys=True).encode()
    with (args.folder / "five.json").open("xb") as handle:
        handle.write(ranked)
    print(
        json.dumps(
            dict(
                rankings=digest(data),
                five=digest(ranked),
                ordering=digest(Path(__file__).with_name("ordering.md").read_bytes()),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
