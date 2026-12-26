"""Apply the same screens to a separately pinned annual procurement and customs snapshot."""

import re

from agreements import agreements
from chain_views import activity, contexts, file_for, procure, results
from flows import form_codes
from follow import actions, breadth, referrals, sectors
from forms_review import selection
from ledger_inputs import connect, fiscal_archive, read, sources
from offer_models import digest
from prior_agreements import FILES as BASES
from prior_agreements import appendix
from review_graph import open_file, recipe, retention, write_graph
from source_checks import check_materials, evidence, exhibits
from supply_market import coverage, relate
from waivers import FILES, match


def windows(year, period):
    if (
        type(year) is not int
        or not 2025 <= year <= 2099
        or not isinstance(period, str)
        or not re.fullmatch(r"20[0-9]{2}(0[1-9]|1[0-2])", period)
        or int(period[:4]) != year
    ):
        raise ValueError("Use the current fiscal year and a matching calendar cut")
    periods = [f"{year - 1}{period[4:]}", period]
    if "202412" in periods:
        raise ValueError("The reference period must be distinct")
    return periods


def validate(manifest):
    year = manifest["fiscal_year"]
    periods = windows(year, manifest["trade_through"])
    history = manifest.get("history", False)
    if type(history) is not bool or (history and year > 2027):
        raise ValueError("Use a supported history window")
    expected = {"prime.zip", "sub.zip", *(f"IMDB{p[2:]}.ZIP" for p in periods)}
    if set(manifest["files"]) != expected:
        raise ValueError(f"Expected these four files: {sorted(expected)}")
    for name, record in manifest["files"].items():
        if (
            type(record["bytes"]) is not int
            or record["bytes"] <= 0
            or not re.fullmatch("[0-9a-f]{64}", record["sha256"])
        ):
            raise ValueError(f"Check receipt {name}")
        if name.endswith(".zip") and (type(record["rows"]) is not int or record["rows"] <= 0):
            raise ValueError("Require a positive row count for each procurement file")
    return year, periods


def bundle_path(root, folder):
    manifest = read(folder / "snapshot.json")
    year, _ = validate(manifest)
    version = digest([manifest, recipe()])
    return root / "scans" / version / f"FY{year}.duckdb"


def scan(root, folder):
    # Hold USGS and waiver files fixed. Never write into the locked experiment.
    manifest = read(folder / "snapshot.json")
    year, periods = validate(manifest)
    files = manifest["files"]
    target = bundle_path(root, folder)
    receipts = {
        k: v["sha256"]
        for k, v in (sources() | exhibits() | FILES).items()
        if k in {"enduses.zip", "minerals.zip", "IMDB2412.ZIP"} or k in exhibits() or k in FILES
    }
    receipts.update({k: v["sha256"] for k, v in files.items()})
    history = manifest.get("history", False)
    if history:
        receipts.update({k: v["sha256"] for k, v in BASES.items()})
        for y in range(2022, year):
            name = "contracts.zip" if y == 2025 else f"contracts{y % 100}.zip"
            receipts[name] = sources()[name]["sha256"]
    with connect(root / "scratch") as db:
        contexts(db, root / "raw", root / "cache", ["202412", *periods], (folder, files))
        check_materials(db)
        evidence(root / "raw")
        prime, sub = [
            fiscal_archive(db, folder / k, root / "cache", files[k], year, k == "sub.zip")
            for k in ["prime.zip", "sub.zip"]
        ]
        procure(db, prime)
        activity(db, year, periods[-1])
        earlier = [file_for(db, root, y) for y in range(2022, year)] if history else []
        relate(db, sub, earlier[2:] + [prime])
        report = coverage(db)
        if history:
            report["supplement"] = appendix(db, root / "raw")
        report["vehicles"] = agreements(db, earlier + [prime], year if history else None)
        if history:
            report["retention"] = retention(db, root, year)
        report["waivers"] = match(db, root / "raw")
        report["office"], labels = selection(db)
        report["edges"] = write_graph(db, root, year, labels, snapshot=(target, receipts))
        allowed = results(
            db,
            """SELECT code FROM by_form WHERE period IN (?,?)
                                GROUP BY code HAVING count(*)=2""",
            periods,
        )
        if not allowed:
            raise ValueError("Empty matched trade window")
    with open_file(target) as local:
        report["actions"] = actions(local)
        report["recipients"] = breadth(local)
        report["referrals"] = referrals(local)
        report["sectors"] = sectors(local)
    return {
        "version": target.parent.name,
        "fiscal_year": year,
        "trade_windows": periods,
        "unmatched_forms": sorted(set(form_codes()) - {x["code"] for x in allowed}),
        "first_agreement_year": 2016 if history else year,
        "first_prime_year": 2022 if history else year,
        "first_subcontract_anchor": 2024 if history else year,
        "basis": "The historical industry, USGS and waiver references stay fixed.",
        "report": report,
    }
