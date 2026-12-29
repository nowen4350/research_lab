"""All shipment checks offline. With no arguments check the published aggregates only."""

import argparse
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import trade_signal as main
import trade_signal_balance as audit
import trade_signal_japan_score as japan
import trade_signal_motors as vehicles
import trade_signal_transfer_score as transfer
from tariff_inputs import TRAIN
from trade_signal_data import MENU_FILES, META, PRIVATE
from trade_signal_japan import INPUTS, TEST
from trade_signal_prior import RELEASE


def ledger():
    """The complete set of release inputs, relative to .local. No prefix scans."""
    annexes = {name + ".pdf" for name in (*TRAIN, "sept19", "dec19")}
    tariff = set(MENU_FILES) | set(vehicles.ORIGINAL) | annexes
    extra = PRIVATE.relative_to(".local")
    files = {}
    for ledger, directory, length in (
        (META, Path("tariff-test/v1"), 17),
        (INPUTS, extra / "jp", 23),
        (TEST, extra / "jp", 6),
        (vehicles.LEDGER, extra / "motors", 61),
    ):
        docs = json.loads(ledger.read_text())["documents"]
        selected = tariff if ledger == META else set(docs)
        if len(selected) != length:
            raise ValueError("Changed input count", ledger)
        for name in sorted(selected):
            path = str(directory / name)
            if Path(name).name != name or name in ("", "..") or path in files:
                raise ValueError("Unsafe or repeated source path")
            files[path] = docs[name]
    return files


def specification():
    """Suggested names for the integrator. The command does not modify a release."""
    return {
        "checks": {
            "trade-signal": [],
            "trade-signal-data": ["tariff-test/v1", str(PRIVATE.relative_to(".local"))],
        },
        "files": sorted(ledger()),
    }


def bacidoc(root):
    with ZipFile(root / "baci.zip") as z:
        readme = z.read("Readme.txt").decode("utf-8")
        if not all(
            x in readme
            for x in (
                "Version: 202601",
                f"Release Date: {RELEASE:%Y %m %d}",
                "Values in thousand USD and quantities in metric tons.",
                "i: exporter",
                "j: importer",
                "k: product",
                "v: value",
                "q: quantity",
            )
        ):
            raise ValueError("BACI layout, units or release")
        codes = csv.DictReader(z.read("country_codes_V202601.csv").decode("utf-8-sig").splitlines())
        iso = {int(r["country_code"]): r["country_iso3"] for r in codes}
        if [iso[i] for i in (156, 392, 842)] != ["CHN", "JPN", "USA"]:
            raise ValueError("BACI country identifiers")


def run(root=None, supplements=None):
    if supplements and not root:
        raise ValueError("Use --root for the source replay")
    files = ledger()
    print(
        "Input ledger",
        len(files),
        "files",
        sum(record["bytes"] for record in files.values()),
        "bytes",
    )
    if root:
        bacidoc(root)
    supplements = supplements or PRIVATE
    main.run(root)
    transfer.run(root)
    report = japan.score(supplements / "jp") if root else json.loads(japan.RESULTS.read_text())
    japan.check(report)
    main.compare(japan.RESULTS, report, False)
    vehicles.run(root, supplements / "motors" if root else None)
    audit.run(root)
    print(
        "All source replays matched."
        if root
        else "Aggregate checks passed. No private inputs read."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--root", type=Path, help="Rebuild from tariff-test/v1 and both supplements")
    modes.add_argument(
        "--pin-spec", action="store_true", help="Print a proposed release input list"
    )
    parser.add_argument(
        "--supplements", type=Path, help=f"Parent of jp and motors (default {PRIVATE})"
    )
    args = parser.parse_args()
    if args.pin_spec:
        print(json.dumps(specification(), indent=2))
    else:
        run(args.root, args.supplements)
