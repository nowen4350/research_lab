"""Verify public arithmetic, archived sources or the large external collections."""

import argparse
import hashlib
import logging
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import articles
import company_graph
import cooling_rules
import customs
import documentation
import forecasts
import games
import hudson_test
import magnet_test
import origin_test
import payment_test
import publishing
import quantities
import roster
import terms_test
from cooling_rules import HERE

from data.evidence import anchors, html_text, read


def saved(name):
    return read(HERE / (name + ".json"))


def same(name, result):
    if result != saved(name):
        raise ValueError(f"Changed result in {name}.json")


def files():
    records = saved("files")["documents"]
    if len(records) != 380:
        raise ValueError("Check the snapshot count")
    for name, r in records.items():
        if (
            not re.fullmatch(r"[\w-]+(?:\.(?:json|html|pdf|xlsx))?", name)
            or not r["url"].startswith("https://")
            or r["bytes"] <= 0
            or not re.fullmatch(r"[0-9a-f]{64}", r["sha256"])
        ):
            raise ValueError(f"Invalid metadata for {name}")
    if any(records[k]["sha256"] != v for k, v in terms_test.CATALOG.items()):
        raise ValueError("Changed catalogue or standard")
    for y in range(2023, 2027):
        for m in range(1, 11 if y == 2026 else 13):
            when = y * 100 + m
            a = "may24" if when == 202405 else f"art{when}"
            if records[a + ".json"]["url"] != articles.SERIES.format(when):
                raise ValueError("Count URL drift")
            if 3 <= m <= 9:
                k = "metalmay" if when == 202405 else f"mag{when}"
                if records[k + ".json"]["url"] != magnet_test.PATTERN.format(when):
                    raise ValueError("Mass URL drift")
    return records


def corporate():
    graph = company_graph.build(
        saved("relationships"), saved("companies"), saved("purchases"), files()
    )
    other = HERE.parent / "production-graph"
    return company_graph.previous(
        graph,
        read(other / "graph.json"),
        read(other / "periods.json"),
        read(other / "purchasing-results.json")["owner_windows"],
    )


def count_series(pairs, months):
    a, b = pairs
    if None in pairs:
        return {}
    return {
        str(100 * year + month): value if i == 0 else 0
        for year, value in [(2024, a), (2025, b)]
        for i, month in enumerate(months)
    }


def public():
    same("origin-lock", origin_test.lock())
    case = saved("origin")["case"]
    if (
        origin_test.decision(case) != case["decision"]
        or saved("origin-source")["archive"]["url"] != origin_test.SOURCE
    ):
        raise ValueError("Origin test changed")
    same("payment-lock", payment_test.lock())
    payment = saved("origin")["payment"]
    if (
        payment_test.decision(payment) != payment["decision"]
        or files()["order26.pdf"]["url"] != payment_test.ORDER
    ):
        raise ValueError("Payment comparison changed")
    same("roster-lock", roster.lock())
    same("terms-lock", terms_test.lock())
    print("License records", publishing.check(saved("publishers"), files()))
    print("Two-cohort check", documentation.check(saved("documentation"), saved("publishers")))
    same("articles-lock", articles.lock())
    same("magnets-lock", magnet_test.lock())
    same("customs-lock", customs.locked())
    same("cooling-lock", cooling_rules.lock())
    same("hudson-lock", hudson_test.lock())
    purchases = saved("purchases")
    paired = {y: r["hudson"] for y, r in purchases["exploratory"].items()}
    if hudson_test.decision(paired) != purchases["hudson_parent"]:
        raise ValueError("Parent prediction changed")
    if cooling_rules.decision(purchases["periods"]) != purchases["decision"]:
        raise ValueError("Cooling verdict changed")
    rows = saved("companies")["cn_comparison"]
    (base,) = [t for t in rows if t["cohort"] == "all"]
    if base["reports"] != saved("companies")["coverage"]["cn_reports"]:
        raise ValueError("Incompatible reporting units")
    network = corporate()
    print(f"{len(network['entities'])} nodes, {len(network['edges'])} dated or scoped edges")

    products = quantities.check(saved("quantities"))
    blend = saved("mixtures")["balance"]
    for row in blend["chemical"].values():
        a, b = row["known_mg"]
        r, s = blend["uncoded_bulk_mg"]
        d = row["mass_mg"] - a - b
        if d < 0 or row["china_mg"] != [a + max(0, d - s), a + min(d, r)]:
            raise ValueError("Component arithmetic changed")
    print(f"{products} bulk product bounds, {len(blend['chemical'])} chemical totals")
    flow = saved("shipments")
    for sample, fn, first, last in (
        (flow["mass"]["china_export_kg"], magnet_test.score, [5], [8, 9]),
        (flow["articles"]["us_imports"]["china"], articles.score, [6, 7], [9, 10]),
    ):
        v = sample["2025"]
        # Scores depend only on the two window sums.
        measured = count_series(v["early"], first) | count_series(v["late"], last)
        if fn(measured) != v["decision"]:
            raise ValueError("Wrong registered comparison")
    for k, values in flow["march_2025_cumulative_shortfall"].items():
        t = flow["articles"]["us_imports"][k]["2025"]["march_path"]
        if len(values) != 10 or max(values) != -t["minimum"] or values[-1] != -t["final"]:
            raise ValueError("Monthly gap mismatch")

    odds = saved("forecasts")
    b = odds["before_january"]
    if (
        forecasts.interpolate(*[b[y]["latest"]["center_bp"] for y in ("2030", "2035")])
        != (odds["end_2030_scenarios"])
    ):
        raise ValueError("Forecast clock mismatch")
    w = saved("weights")
    if set(w) != {"deep", "glm", "kimi", "qwen"} or sum(v["shards"] for v in w.values()) != 639:
        raise ValueError("Inspect current listings")
    same("games", games.scenarios())
    print("Synthetic checks", games.check())


def guidance_tokens(text):
    """Compare one sentence only. Do not publish any full quotation."""
    text = " ".join(text.casefold().split())
    opening = "we will continue to follow "
    ending = "from these actions."
    if text.count(opening) != 1 or text.count(ending) != 1:
        raise ValueError("Cannot isolate the guidance sentence")
    body = text.split(opening, 1)[1].partition(ending)
    if not body[1] or "taiwan" not in body[0]:
        raise ValueError("Unexpected guidance")
    return re.findall(r"[a-z0-9]+", opening + body[0] + ending)


def shared_suffix(left, right):
    n = 0
    for a, b in zip(
        reversed(guidance_tokens(left)), reversed(guidance_tokens(right)), strict=False
    ):
        if a != b:
            break
        n += 1
    return n


def archive(root):
    import filings
    import mixtures
    import shipments
    import weights
    from pypdf import PdfReader

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    count = 0
    sources = files()
    for name, entry in sources.items():
        path = root / name
        with path.open("rb") as f:
            if (
                entry["bytes"] != path.stat().st_size
                or entry["sha256"] != hashlib.file_digest(f, "sha256").hexdigest()
            ):
                raise ValueError(f"Changed source {name}")
        if entry.get("checks"):
            if entry.get("encoding") == "gb18030":
                # Retain the exact source bytes. Decode the Taiwan Affairs Office
                # page for the shared UTF-8 HTML checker only after hashing.
                with TemporaryDirectory() as tmp:
                    converted = Path(tmp) / name
                    converted.write_text(path.read_text(encoding="gb18030"), encoding="utf-8")
                    anchors(converted, entry, compact=True)
            else:
                anchors(path, entry, compact=True)
            count += len(entry["checks"])
    print(f"{len(sources)} digests and {count} passage checks")
    n = shared_suffix(
        html_text(root / "lmt2025.html"), PdfReader(root / "oifiling.pdf").pages[21].extract_text()
    )
    if n != 25:
        raise ValueError("Filing overlap mismatch")
    print(f"{n} trailing tokens shared between two issuer statements")
    tokens = [x for line in saved("models").values() for x in line]
    visible = " ".join(html_text(root / "cpsc.html").split())
    if (
        len(set(tokens)) != 42
        or not all(re.search(cooling_rules.model_pattern(s), visible) for s in tokens)
        or "Midea" not in visible
    ):
        raise ValueError("Recall list mismatch")
    for m in (filings, mixtures, forecasts, weights, shipments):
        same(m.__name__, m.collect(root))
    same("quantities", quantities.compare(root))
    same("publishers", publishing.collect(root, sources))
    same("documentation", documentation.collect(root, sources, saved("publishers")))
    print("Rebuilt 8 aggregate files and checked 42 product strings")


def collections(root):
    import companies
    import defense_records

    same("purchases", defense_records.both(root))
    same("companies", companies.run(root))
    c = saved("companies")["coverage"]
    total = sum(r["input_rows"] for r in saved("purchases")["periods"].values())
    print(
        f"{total} actions, {c['reports']} reports, {c['filings_cn']} mark filings, "
        f"{c['apps']} applications and {len(saved('companies')['registry'])} registry rows"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--data", type=Path)
    mode.add_argument("--collections", type=Path)
    mode.add_argument("--firm")
    mode.add_argument("--origin", type=Path)
    args = parser.parse_args()
    if args.data:
        archive(args.data)
    elif args.collections:
        collections(args.collections)
    elif args.origin:
        import origin_data

        result = origin_data.collect(args.origin)
        same("origin", result)
        print(
            result["actions"],
            "actions,",
            result["case"]["matches"],
            "forklift candidate(s),",
            result["case"]["decision"],
            result["payment"]["matches"],
            "exact payment candidate(s),",
            result["payment"]["decision"],
        )
    elif args.firm:
        print(*company_graph.query(corporate(), args.firm), sep="\n")
    else:
        public()


if __name__ == "__main__":
    main()
