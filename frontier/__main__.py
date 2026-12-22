"""Choose a research question, inspect its sources and record what changed."""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

import graph
import question_ledger as book


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=book.DEFAULT_DB, help="local SQLite file")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="create a local notebook and import the public agenda")
    init.add_argument("--empty", action="store_true")
    for name in ("next", "list"):
        p = commands.add_parser(
            name, help="list ready work" if name == "next" else "list all questions"
        )
        p.add_argument("--kind", choices=book.KINDS)
        p.add_argument("--track")
        p.add_argument("--goal", help="restrict to this question and its transitive prerequisites")
        p.add_argument("--minutes", type=int)
        p.add_argument("--limit", type=int, default=5 if name == "next" else None)
    commands.add_parser("show", help="include prerequisites, links and full history").add_argument(
        "id"
    )
    view = commands.add_parser("graph", help="list directed paper links or export with --json")
    view.add_argument("id", help="question ID")
    view.add_argument("--source", help="outgoing links from this paper")
    view.add_argument("--target", help="incoming links to this paper or dataset release")
    view.add_argument("--relation", choices=["cites", graph.USE, *graph.READINGS])
    reuse = commands.add_parser("reuse", help="compare shared inputs with recorded citations")
    reuse.add_argument("id", help="question ID")
    reuse.add_argument("dataset", help="versioned identifier such as data:gbd:2021")
    reuse.add_argument("reference", help="PMID of a separate reference report")
    cite = commands.add_parser("cite", help="read papers --json show or overlap on stdin")
    cite.add_argument("id", help="question ID")
    relate = commands.add_parser("relate", help="record a researcher's interpretation")
    relate.add_argument("id", help="question ID")
    relate.add_argument("source")
    relate.add_argument("relation", choices=[graph.USE, *graph.READINGS])
    relate.add_argument("target")
    relate.add_argument("reason")
    relate.add_argument("--at", required=True, help="location in target, or source for uses_data")
    relate.add_argument("--by", required=True)
    commands.add_parser("import-graph", help="load a reviewed paper graph").add_argument(
        "file", type=Path
    )
    match = commands.add_parser("matches", help="inspect candidate preprint and journal links")
    match.add_argument("ref", help="arxiv:ID, pmid:ID or a DOI")
    match.add_argument("--path", type=Path, help="local publication-links.parquet")
    lookup = commands.add_parser("search", help="search DuckDB and show related notebook questions")
    lookup.add_argument("source", choices=["arxiv", "pubmed"])
    lookup.add_argument("terms", nargs="*", help="required literal phrases")
    lookup.add_argument(
        "--cited", action="store_true", help="rank arXiv hits by recorded preprint citations"
    )
    lookup.add_argument("--available", action="store_true", help="require nonempty arXiv Markdown")
    lookup.add_argument("--titles", action="store_true")
    lookup.add_argument(
        "--unseen", action="store_true", help="exclude IDs referenced in this notebook"
    )
    lookup.add_argument("--path", type=Path, help="arXiv catalog folder or native PubMed file")
    lookup.add_argument("--limit", type=int, default=10)
    index = commands.add_parser(
        "index-screen", help="build a local copy of the PubMed title screen"
    )
    index.add_argument("cache", type=Path, help="evidence-frontier cohort.jsonl.gz")
    index.add_argument("--out", type=Path)
    for name in ("add", "link", "note", "claim", "release", "resolve", "park", "reopen"):
        p = commands.add_parser(name)
        p.add_argument("id")
        p.add_argument("--by", required=True, help="investigator or agent name")
        if name == "add":
            p.add_argument("question")
            for field in ("track", "reason", "next-step", "test"):
                p.add_argument("--" + field, required=True)
            p.add_argument("--kind", choices=book.KINDS, required=True)
            p.add_argument("--priority", type=int, choices=range(1, 6), default=3)
            p.add_argument(
                "--minutes", type=int, required=True, help="estimated time for the next step"
            )
            p.add_argument("--needs", action="append", default=[])
        elif name == "link":
            p.add_argument("kind", choices=("needs", "related"))
            p.add_argument("other")
        elif name == "claim":
            p.add_argument("--lease", type=int, default=60, help="minutes until the claim expires")
        elif name != "release":
            p.add_argument("text")
            p.add_argument(
                "--ref", required=name == "resolve", help="paper ID, URL or evidence path"
            )
            if name == "note":
                p.add_argument("--kind", choices=book.OBSERVATIONS, default="note")
    return parser


def run(args):
    name = args.command
    if name == "index-screen":
        from literature import PUBMED, index_screen

        return index_screen(args.cache, args.out or PUBMED)
    with book.connect(args.db, create=name == "init") as db:
        if name == "init":
            added = 0
            links = 0
            if not args.empty:
                added, links = graph.load_catalog(db)
            return {
                "database": str(args.db),
                "added": added,
                "links_added": links,
                "ready": len(book.queue(db)),
                "total": len(book.queue(db, ready=False)),
            }
        if name in ("graph", "cite", "relate", "import-graph", "reuse"):
            if not db.execute("PRAGMA table_info(paper_links)").fetchone():
                raise ValueError("Run init --empty to add paper links to this notebook")
            if name == "graph":
                return graph.select(db, args.id, args.source, args.target, args.relation)
            if name == "reuse":
                return graph.reuse(db, args.id, args.dataset, args.reference)
            if name == "import-graph":
                return graph.load(db, graph.parse(args.file.read_bytes()))
            if name == "cite":
                return graph.load(db, graph.citations(args.id, graph.parse(sys.stdin.read())))
            edge = dict(
                source=args.source,
                relation=args.relation,
                target=args.target,
                reason=args.reason,
                locator=args.at,
                author=args.by,
            )
            return graph.load(db, graph.document(args.id, [edge]))
        if name in ("next", "list"):
            return book.queue(
                db,
                ready=name == "next",
                kind=args.kind,
                track=args.track,
                goal=args.goal,
                minutes=args.minutes,
                limit=args.limit,
            )
        if name == "matches":
            from literature import matches

            return matches(args.ref, args.path)
        if name == "search":
            from literature import search

            return search(
                db,
                args.source,
                args.terms,
                path=args.path,
                titles=args.titles,
                unseen=args.unseen,
                limit=args.limit,
                cited=args.cited,
                available=args.available,
            )
        if name in ("add", "link", "note"):
            with book.writing(db):
                if name == "add":
                    book.add(db, vars(args), args.by)
                    for parent in args.needs:
                        book.link(db, args.id, parent, "needs", args.by)
                elif name == "link":
                    book.link(db, args.id, args.other, args.kind, args.by)
                else:
                    if args.kind != "note" and not args.ref:
                        raise ValueError("Include a source with --ref for this evidence")
                    book.log(db, args.id, args.by, args.kind, args.text, args.ref)
        elif name != "show":
            book.transition(
                db,
                args.id,
                name,
                args.by,
                getattr(args, "text", None),
                getattr(args, "ref", None),
                getattr(args, "lease", 60),
            )
        return book.brief(db, args.id)


def print_result(data):
    if isinstance(data, list):
        for row in data:
            time = f"  ~{row['minutes']} min" if row["status"] == "ready" else ""
            print(f"{row['id']}  {row['status']}  {row['kind']}{time}")
            print(row["question"])
            if row["status"] == "ready":
                print(f"  {row['next_step']}")
                if "progress_ref" in row:
                    print(" ", row["progress_ref"])
            print()
        if not data:
            print("No questions match these filters.")
    elif "version" in data and "links" in data:
        for edge in data["links"]:
            print(edge["source"], edge["relation"], edge["target"])
            if "reason" in edge:
                print(f"  {edge['reason']} ({edge['locator']}, {edge['author']})")
            else:
                print(" ", edge["snapshot"])
        if not data["links"]:
            print("No matching paper links.")
    elif "hits" in data:
        scope = "titles" if data["titles_only"] else "titles and abstracts"
        print(data["snapshot"], "·", scope, "·", len(data["hits"]), "shown")
        for r in data["hits"]:
            print(f"{r['ref']}  {r['year']}  {r['title']}")
            if "citation_count" in r:
                count = r["citation_count"]
                cites = (
                    f"{count:,} citing works, rank {r['citation_rank']:,}"
                    if count is not None
                    else "No citation match"
                )
                print(" ", cites, "·", "Markdown" if r["has_text"] else "No Markdown")
            if r["mentioned_in"]:
                print("  Mentioned in", ", ".join(r["mentioned_in"]))
    elif "history" in data:
        print(data["id"], "·", data["status"], "·", data["kind"], "·", data["track"])
        if data["holder"]:
            print("Claimed by", data["holder"])
        print(data["question"], "\n" + data["reason"])
        heading = "Original step" if data["status"] == "resolved" else "Next step"
        print(f"\n{heading}\n" + data["next_step"])
        if "progress_ref" in data:
            print(" ", data["progress_ref"])
            print("\nOriginal step\n" + data["original_step"])
        print("\nCheck\n" + data["test"])
        for link in data["links"]:
            print(f"  {link['kind']}  {link['id']} ({link['status']})")
        for note in data["history"]:
            if note["kind"] not in ("created", "needs", "related"):
                print(f"\n{note['time_utc']}  {note['author']}  {note['kind']}\n{note['body']}")
                if note["ref"]:
                    print(" ", note["ref"])
    else:
        print(json.dumps(data, indent=2))


def main():
    os.umask(0o077)
    parser = arguments()
    args = parser.parse_args()
    try:
        result = run(args)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    if args.json:
        if args.command == "graph" and not result["links"]:
            parser.error("No matching paper links to export")
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.command == "graph" else None))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
