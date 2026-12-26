"""Run the supply review locally. Only collect --download accesses the network."""

import argparse
import json
from pathlib import Path

from annual_scan import bundle_path, scan
from budget import check_year, validate_budget
from chain_views import contexts, single
from flows import form_codes
from follow import actions, breadth, company, dossier, profile, queue, referrals, sectors
from forms_review import commodity_check, selection
from ledger_inputs import HERE, connect, file_digest, read, sources
from offer_check import evaluate, training
from prior_agreements import appendix
from review_graph import adjacent, open_file, open_graph, retention, write_graph
from source_checks import check_materials, evidence, ferroniobium, manganese, orders
from supply_collect import collect
from supply_market import market
from supply_trace import attach_prior, checked_sheet, plan, tally
from waivers import match

YEARS = (2024, 2025, 2026)
DEFAULT = Path(".local/resilience-graph")


def emit(value):
    print(json.dumps(value, sort_keys=True, indent=2, allow_nan=False))


def context(db, root):
    tapes = contexts(
        db, root / "raw", root / "cache", ["202312", "202412", "202510", "202512", "202610"]
    )
    exposure = commodity_check(db)
    return {
        "trade_checks": tapes,
        "trade": exposure,
        "manganese_ppm": manganese(db),
        "verified_net_series": check_materials(db),
        "forms": len(form_codes()),
        "mapped_materials": len(set(form_codes().values())),
        "use_coverage": single(
            db,
            """SELECT count(*) AS historical,
            count(DISTINCT industry) AS industries,count(DISTINCT material) AS materials
            FROM linked""",
        ),
    }


def archive(db, root):
    report = context(db, root)
    report["supplement"] = appendix(db, root / "raw")
    evidence(root / "raw")
    for year in YEARS:
        row = market(db, root, year)
        if year > min(YEARS):
            row["retention"] = retention(db, root, year)
        row["waiver"] = match(db, root / "raw")
        row["office"], labels = selection(db)
        if year == 2025:
            row["order_checks"] = orders(db, root / "raw")
        if year == 2026:
            row["grade_check"] = ferroniobium(db, root / "raw")
        row["edges"] = write_graph(db, root, year, labels)
        with open_graph(root, year) as g:
            row["actions"] = actions(g)
            row["recipients"] = breadth(g)
            row["referrals"] = referrals(g)
            row["sectors"] = sectors(g)
            if year > min(YEARS):
                row["followup"] = attach_prior(g, root, year)
            if year == 2026:
                row["sample"], _, _ = plan(g, row["followup"]["supplier_links"])
            row["queues"] = {
                name: queue(g, name, 1)[0]["available"]
                for name in ("bids", "renewals", "shared", "sources", "qualify")
            }
            for material in ("Manganese", "Antimony", "Niobium", "Tantalum"):
                dossier(g, material)
                adjacent(g, "material:" + material, 1)
        report[str(year)] = row
    return report


def full_bids(root):
    with connect(root / "scratch") as db:
        predictions, receipt = training(db, root)
        result = evaluate(db, root, predictions, receipt)
    return result


def full_budget(root):
    with connect(root / "scratch") as db:
        return {str(year): check_year(db, root, year) for year in (2023, *YEARS)}


def public(report, frozen, scored):
    lock = read(HERE / "budget-lock.json")
    hits = validate_budget(lock, read(HERE / "budget-results.json"))
    if (
        lock["inputs"] != sources()["contracts22.zip"]["sha256"]
        or frozen["forms"] != file_digest(HERE / "forms.json")
        or frozen["protocol"] != file_digest(HERE / "protocol.md")
        or any(sources()[k]["sha256"] != v for k, v in frozen["input_digests"].items())
    ):
        raise ValueError("Check input locks")
    if report["forms"] != len(form_codes()) or len(report["trade_checks"]) != 5:
        raise ValueError("Missing trade forms")
    if (
        frozen["predictions"] != report["2025"]["reviews"]["pairs"]
        or scored["known"] > scored["funnel"]["observed"]
        or scored["scorable"] < 100
    ):
        raise ValueError("Check forecast population")
    for y in YEARS:
        obj = report[str(y)]
        p, s, h = obj["purchases"], obj["subawards"], obj["reviews"]
        if (
            not 0 < p["keys"] <= p["keys_before_check"] <= p["included_actions"] <= p["rows"]
            or not 0 < s["keyed"] == s["accounted"] <= s["positive"] <= s["reports"]
            or sum(s["status"].values()) != s["report_keys"]
            or not 0 < h["shared_stable"] <= h["shared_sub"] <= h["two_primes"] <= h["pairs"]
            or obj["edges"]["reported recipient"] != p["keys"]
            or obj["edges"]["reported subrecipient"] != s["status"]["eligible"]
        ):
            raise ValueError(f"Coverage failed FY{y}")
        v = obj["vehicles"]
        if (
            v["orders"] != sum(v["status"].values())
            or v["few_without_bids"]["pairs"] != h["few_unobserved"]
            or obj["edges"]["references agreement"] != v["orders"]
        ):
            raise ValueError("Missing agreements")
        if y > min(YEARS):
            r = obj["retention"]
            links = obj["followup"]
            prior = report[str(y - 1)]["reviews"]["shared_stable"]
            if not (
                r["pairs"] == prior
                and r["other_award_keys"] <= r["same_supplier"] <= r["two_reporting"]
                and r["two_reporting"] <= r["pairs_again"] <= r["pairs"]
                and links["supplier_links"] == r["paths_on_other_keys"]
                and links["same_base"]
                <= links["repeated_base_reviews"]
                <= links["repeated_reviews"]
                <= obj["referrals"]["distinct_pairs"]
            ):
                raise ValueError("Check carry-over")
            if y == 2026 and links["supplier_links"] != obj["sample"]["per_arm"]:
                raise ValueError("Incomplete matched review")
        checks = obj["referrals"]
        expected = {
            "markets": h["pairs"],
            "reviews": checks["distinct_pairs"],
            "reporting": h["two_primes"],
            "shared": h["shared_stable"],
            "check_base": checks["check_base"],
            "check_bidders": checks["check_bidders"],
            "repeated": checks["check_sub"],
            "prior_shared": obj.get("retention", {}).get("pairs", 0),
            "prior_observable": obj.get("retention", {}).get("two_reporting", 0),
        }
        if any(sum(x[k] for x in obj["sectors"].values()) != n for k, n in expected.items()):
            raise ValueError("Industry coverage changed")
        if (
            checks["distinct_pairs"] != obj["queues"]["qualify"]
            or checks["check_base"] != v["few_without_bids"]["full_one"]
            or checks["check_bidders"] != h["both"]
            or checks["check_sub"] != obj.get("retention", {}).get("other_award_keys", 0)
        ):
            raise ValueError("Review queues changed")
        stock = obj["office"]
        who = obj["recipients"]
        if not (
            0
            <= who["several_materials"]
            <= who["several_forms"]
            <= who["recipients"]
            <= who["award_recipient_pairs"]
            <= who["identified_actions"]
            <= sum(g["actions"] for g in stock["forms"].values())
            and who["cross_material_pairs"] <= who["award_recipient_pairs"]
        ):
            raise ValueError("Stockpile recipients multiplied")
        if (
            sum(stock["outside"].values()) + sum(g["actions"] for g in stock["forms"].values())
            != stock["positive_actions"]
        ):
            raise ValueError("Office coverage failed")
        if sum(row["listings"] for row in obj["waiver"]["coverage"]) != 364:
            raise ValueError("Waiver frame changed")
    return {
        "years": len(YEARS),
        "prime_actions": sum(report[str(y)]["purchases"]["rows"] for y in YEARS),
        "subaward_rows": sum(report[str(y)]["subawards"]["reports"] for y in YEARS),
        "trade_forms": len(form_codes()),
        "test_pairs": scored["scorable"],
        "budget_hits": hits,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=DEFAULT)
    cli = ap.add_subparsers(dest="command", required=True)
    for cmd in ("check", "build", "score", "budget", "replay", "sample"):
        cli.add_parser(cmd)
    cli.add_parser("tally").add_argument("returned", type=Path)
    cli.add_parser("scan").add_argument("folder", type=Path)
    live = cli.add_parser("collect")
    live.add_argument("folder", type=Path)
    live.add_argument("--year", type=int, required=True)
    live.add_argument("--through", required=True)
    live.add_argument("--release", help="Treasury archive date YYYYMMDD")
    live.add_argument("--history", action="store_true", help="Carry forward earlier lab files")
    live.add_argument("--download", action="store_true", help="Fetch missing public ZIPs")
    for cmd in ("queue", "material", "links", "actions", "pair", "company", "sectors"):
        c = cli.add_parser(cmd)
        view = c.add_mutually_exclusive_group()
        view.add_argument("--year", type=int, choices=YEARS, default=2026)
        view.add_argument("--snapshot", type=Path)
        if cmd in ("queue", "links", "pair", "company"):
            c.add_argument("--limit", type=int, default=5)
        if cmd == "queue":
            c.add_argument("queue", choices=("bids", "shared", "renewals", "sources", "qualify"))
        if cmd in ("material", "links", "pair", "company"):
            c.add_argument("key")
    args = ap.parse_args()
    root = args.root
    if args.command in ("sample", "tally"):
        sheet, arms = checked_sheet(root)
        emit(sheet if args.command == "sample" else tally(sheet, arms, read(args.returned)))
        return
    if args.command == "check":
        emit(
            public(
                read(HERE / "results.json"),
                read(HERE / "offer-lock.json"),
                read(HERE / "offer-results.json"),
            )
        )
        return
    if args.command in ("build", "score", "budget", "replay"):
        if args.command in ("build", "replay"):
            with connect(root / "scratch") as db:
                result = archive(db, root)
            if args.command == "build":
                emit(result)
                return
            if result != read(HERE / "results.json"):
                raise ValueError("Graph replay differs")
        if args.command in ("score", "replay"):
            scored = full_bids(root)
            if args.command == "score":
                emit(scored)
                return
            if scored != read(HERE / "offer-results.json"):
                raise ValueError("First test differs")
        report = full_budget(root)
        if args.command == "budget":
            emit(report)
            return
        if report != read(HERE / "budget-results.json"):
            raise ValueError("Second test differs")
        emit({"checked": ["graph", "offer forecasts", "fixed queues"], "years": len(report)})
        return
    if args.command == "collect":
        collect(args.folder, args.year, args.through, args.release, args.download, args.history)
    if args.command in ("collect", "scan"):
        emit(scan(root, args.folder))
        return
    source = (
        open_file(bundle_path(root, args.snapshot))
        if args.snapshot
        else open_graph(root, args.year)
    )
    with source as db:
        if args.command == "links":
            emit(adjacent(db, args.key, args.limit))
        elif args.command == "company":
            emit(company(db, args.key, args.limit))
        elif args.command == "sectors":
            emit(sectors(db))
        elif args.command == "queue":
            emit(queue(db, args.queue, args.limit))
        elif args.command == "pair":
            emit(profile(db, args.key, args.limit))
        elif args.command == "material":
            emit(dossier(db, args.key))
        else:
            emit(actions(db))


if __name__ == "__main__":
    main()
