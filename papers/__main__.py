"""Search the installed paper collections. Nothing is fetched from the web."""

import argparse
import json
import os
import sqlite3
from pathlib import Path

import duckdb

from .library import DEFAULT, Library, Unavailable
from .query import SOURCES


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=DEFAULT, help="private installation JSON")
    p.add_argument("--json", action="store_true", help="write a machine-readable response")
    commands = p.add_subparsers(dest="op", required=True)
    commands.add_parser("info", help="show installed collections, snapshots and coverage")
    s = commands.add_parser("search", help="match all words or quoted phrases")
    s.add_argument("q", help='for example, \'"rare disease*" "knowledge graph*"\'')
    s.add_argument("--source", choices=(*SOURCES, "both"), help="default both, arXiv for body")
    s.add_argument(
        "--scope",
        choices=("title", "abstract", "body"),
        default="title",
        help="titles, titles and abstracts, or local arXiv Markdown",
    )
    s.add_argument("--after", type=int, help="first year, inclusive")
    s.add_argument("--before", type=int, help="last year, inclusive")
    s.add_argument(
        "--order",
        choices=("newest", "oldest", "cited"),
        default="newest",
        help="cited uses arXiv records with reported counts only",
    )
    s.add_argument("--available", action="store_true", help="require a local arXiv body")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--offset", type=int, default=0)
    commands.add_parser("show", help="read an abstract and its links").add_argument("ref")
    commands.add_parser("cards", help="resolve a list of paper IDs").add_argument("refs", nargs="+")
    commands.add_parser("overlap", help="compare 2–20 PubMed reference lists").add_argument(
        "refs", nargs="+"
    )
    read = commands.add_parser("passage", help="read up to 6,000 characters of local arXiv text")
    read.add_argument("ref")
    read.add_argument("--phrase", default="", help="find this literal phrase")
    read.add_argument("--start", type=int, default=0, help="character offset to begin at")
    serve = commands.add_parser("serve", help="start the read-only browser on loopback")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--base", default="/")
    serve.add_argument("--origin", help="additional trusted HTTPS origin of a private proxy")
    return p


def line(hit):
    if hit.get("missing"):
        print(hit["ref"], "absent from this snapshot")
        return
    tags = []
    if hit["flagged"]:
        tags.append("check publication status")
    if hit["has_text"]:
        tags.append("local text")
    if hit["cites"] is not None:
        tags.append(f"{hit['cites']:,} preprint citations")
    meta = " · ".join(
        filter(None, [str(hit["year"] or "undated"), hit["ref"], hit["venue"], *tags])
    )
    print(f"{meta}\n  {hit['title'] or 'Untitled'}")


def print_result(op, result):
    if op == "info":
        for name, value in result["collections"].items():
            counts = value["counts"]
            print(
                f"{name} · {value['snapshot']}\n"
                f"  {counts['records']:,} records · {counts['abstracts']:,} abstracts · "
                f"{counts['bodies']:,} bodies · {counts['flagged']:,} flagged"
            )
            print(" ", value["credit"])
        print("Local body reader", "available" if result["bodies"] else "not configured")
    elif op == "search":
        sources = " · ".join(
            f"{name} {data['total']:,}" for name, data in result["sources"].items()
        )
        print(f"{result['total']:,} records · {sources} · {result['query']['scope']}")
        for hit in result["hits"]:
            line(hit)
        if result["query"]["offset"] + len(result["hits"]) < result["total"]:
            print("More matches available. Use --offset or narrow the year range.")
    elif op == "show":
        line(result)
        print(result["authors"])
        print(" · ".join(result["types"] + result["subjects"]))
        print("\n" + (result["abstract"] or "Abstract not supplied.") + "\n")
        if result["doi"]:
            print("DOI", result["doi"])
        if result["same_doi"]:
            print("DOI candidates", " ".join(x["ref"] for x in result["same_doi"]))
        if "references" in result:
            print(
                f"{len(result['references'])} recorded PubMed references",
                " ".join(result["references"]),
            )
        print(result["credit"])
    elif op == "passage":
        if not result["found"]:
            print("No further matches in this extraction.")
        else:
            print(result["text"])
            print(
                f"\n{result['ref']} · chars {result['start']}–{result['end']} "
                f"of {result['length']} · continue with --start {result['next']}"
            )
    elif op == "cards":
        for hit in result:
            line(hit)
    elif op == "overlap":
        for hit in result["papers"]:
            print(
                hit["ref"],
                hit["recorded"],
                "recorded · cites in set",
                ", ".join(hit["cites_selected"]) or "none recorded",
            )
        print(f"{result['shared_total']} shared of {result['distinct']} distinct recorded sources")
        for hit in result["shared"]:
            line(hit)
            print("  Cited by", ", ".join(hit["cited_by"]))
        print("Coverage is incomplete. An overlap alone cannot establish study dependence.")


def main():
    os.umask(0o077)
    parser = arguments()
    args = vars(parser.parse_args())
    config = args.pop("config")
    as_json = args.pop("json")
    op = args.pop("op")
    try:
        library = Library.load(config)
        if op == "serve":
            from .server import serve

            serve(library, **args)
            return
        if op == "search":
            if args["source"] is None:
                args["source"] = (
                    "arxiv"
                    if args["scope"] == "body" or args["available"] or args["order"] == "cited"
                    else "both"
                    if len(library.collections) == 2
                    else library.collections[0]
                )
            args = {"query": args}
        result = library.request({"op": op, **args})
        if as_json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            print_result(op, result)
    except (OSError, ValueError, LookupError, Unavailable, duckdb.Error, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
