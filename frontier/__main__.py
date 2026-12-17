"""Choose a research question, inspect its sources and record what changed."""

import argparse
import json
import os
import sqlite3
from pathlib import Path

import ledger as book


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
        p.add_argument("--minutes", type=int)
        p.add_argument("--limit", type=int, default=5 if name == "next" else None)
    commands.add_parser("show", help="include prerequisites, links and full history").add_argument(
        "id"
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
            if not args.empty:
                entries = json.loads((book.HERE / "agenda.json").read_text())
                added = book.seed(db, entries)
            return {
                "database": str(args.db),
                "added": added,
                "ready": len(book.queue(db)),
                "total": len(book.queue(db, ready=False)),
            }
        if name in ("next", "list"):
            return book.queue(
                db,
                ready=name == "next",
                kind=args.kind,
                track=args.track,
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
            print(f"{row['id']}  {row['status']}  {row['kind']}  ~{row['minutes']} min")
            print(row["question"])
            print(f"  {row['next_step']}\n")
        if not data:
            print("No questions match these filters.")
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
        print("\nNext step\n" + data["next_step"] + "\n\nCheck\n" + data["test"])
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
        print(json.dumps(result, ensure_ascii=False))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
