"""Check update counts against NLM and independently reconstruct the winning PMIDs."""

import argparse
import re
import time
from pathlib import Path

from .acquire import NLM, atomic, encode
from .records import STRIDE
from .snapshot import connect, current, source, views
from .stage import stage


def parse_stats(file, text):
    ids = re.findall(r"Filename: (pubmed\d+n\d+\.xml) ", text)
    if ids != [file.name.removesuffix(".gz")]:
        raise ValueError(f"Mismatched NLM statistics for {file.name}")
    counts = {}
    for label in ["Citation Set Total", "Deletes"]:
        matches = re.findall(rf">{label}</td>\s*<td[^>]*>(\d+)</td>", text)
        if len(matches) != 1:
            raise ValueError(f"Missing {label} in {file.name} statistics")
        counts[label] = int(matches[0])
    return dict(
        file_number=file.number, records=counts["Citation Set Total"], deletions=counts["Deletes"]
    )


def collect(root, files):
    client = NLM()
    result = []
    for file in files:
        if file.section != "updatefiles":
            continue
        page = file.name.removesuffix(".xml.gz") + "_stats.html"
        path = root / "stats" / page
        if not path.exists():
            data = client.get("updatefiles/" + page)
            parse_stats(file, data.decode())
            atomic(path, data)
            time.sleep(1)
        result.append(parse_stats(file, path.read_text()))
        if len(result) % 50 == 0:
            print("NLM statistics", len(result), flush=True)
    if not result:
        raise ValueError("No update files to compare")
    return result


def audit(root, scope):
    manifest = current(root, scope)
    if not manifest:
        raise ValueError("No local snapshot")
    rows = manifest["sources"]
    stats = collect(root, [source(row) for row in rows])
    expected = root / f"{scope}-update-counts.json"
    atomic(expected, encode(stats))
    paths = stage(root, rows)
    with connect(root) as db:
        db.read_parquet(paths).create_view("events")
        db.read_json(str(expected)).create_view("expected")
        views(db, f"{root}/", manifest["parts"])
        mismatches = db.execute(f"""WITH observed AS (
            SELECT event_id // {STRIDE} file_number,
                   countif(NOT deleted) records, countif(deleted) deletions
            FROM events GROUP BY 1
        )
        SELECT e.file_number FROM expected e LEFT JOIN observed o USING (file_number)
        WHERE e.records IS DISTINCT FROM o.records
           OR e.deletions IS DISTINCT FROM o.deletions LIMIT 10""").fetchall()
        if mismatches:
            raise ValueError(f"Counts disagree with NLM: {mismatches}")
        print("Matched", len(stats), "NLM update summaries", flush=True)
        missing, extra = db.execute("""WITH winners AS (
            SELECT pmid, max(event_id) event_id FROM events
            GROUP BY pmid HAVING NOT arg_max(deleted,event_id)
        )
        SELECT countif(a.pmid IS NULL), countif(w.pmid IS NULL)
        FROM winners w FULL OUTER JOIN articles a ON w.pmid=a.pmid AND w.event_id=a.event_id
        """).fetchall()[0]
        if missing or extra:
            raise ValueError(f"{missing} missing or stale, {extra} extra article versions")
        print("PMID and winning version comparison: 0 missing, 0 extra")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--collect-only", action="store_true")
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    if args.collect_only:
        result = collect(args.root, NLM().discover())
        print("Collected", len(result), "update summaries")
    else:
        audit(args.root.resolve(), "sample" if args.sample else "full")
