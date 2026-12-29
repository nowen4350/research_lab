"""Offline replay. The default checks the study's public aggregates and commitments."""

import argparse
import json
import re
from pathlib import Path

import retaliation_arrivals as arrivals
import retaliation_beef as beef
import retaliation_dispatch as dispatch
import retaliation_history as history
import retaliation_mobility as mobility
from retaliation_availability import SUPPLEMENT
from retaliation_data import HERE, PRIVATE, SOURCES, digest, sha
from retaliation_inputs import LOCAL, OLD, TARIFF
from retaliation_mirror import LEDGER as MIRROR_INPUTS
from retaliation_observations import FLOW_DIR
from retaliation_observations import LEDGER as IMPORTS
from retaliation_shortlist_plan import ADDITIONS
from retaliation_verify import published, quick, require


def ledger():
    """Select exact input filenames from the old and new source ledgers."""
    entries = {}

    def include(folder, documents, expected):
        if len(documents) != expected:
            raise ValueError("Unexpected source count")
        for name, meta in documents.items():
            path = str(Path(folder) / name)
            if (
                Path(name).name != name
                or name in ("", "..")
                or path in entries
                or not re.fullmatch("[0-9a-f]{64}", meta["sha256"])
                or meta["bytes"] <= 0
            ):
                raise ValueError("Unsafe or repeated source path")
            entries[path] = meta

    old = json.loads((HERE / "target-inputs.json").read_bytes())["documents"]
    include(TARIFF, {k: old[k] for k in (*OLD, "baci.zip")}, 14)
    include(LOCAL, json.loads(SOURCES.read_bytes())["documents"], 29)
    include(LOCAL, json.loads(SUPPLEMENT.read_bytes())["documents"], 13)
    include(FLOW_DIR, json.loads(IMPORTS.read_bytes())["documents"], 81)
    new = json.loads(MIRROR_INPUTS.read_bytes())
    include(LOCAL, {"us-month.json": new["catalog"]}, 1)
    include(FLOW_DIR, new["documents"], 24)
    include(LOCAL, json.loads(ADDITIONS.read_bytes())["documents"], 9)
    include(beef.DIR, json.loads(beef.LEDGER.read_bytes())["documents"], 45)
    include(dispatch.DIR, json.loads(dispatch.MDIC.read_bytes())["documents"], 6)
    include(arrivals.DIR, json.loads(arrivals.LEDGER.read_bytes())["documents"], 24)
    include(mobility.DIR, json.loads(mobility.LEDGER.read_bytes())["documents"], 3)
    include(history.DIR, json.loads(history.LEDGER.read_bytes())["documents"], 3)
    return entries


def specification():
    return {
        "checks": {
            "retaliation-transfer": [],
            "retaliation-transfer-data": [TARIFF, str(PRIVATE.relative_to(".local"))],
        },
        "files": sorted(ledger()),
    }


def confirm(name, result):
    path = published(name)
    text = json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    if text.encode() != path.read_bytes():
        different = digest(json.loads(path.read_bytes())) != digest(result)
        raise ValueError(f"{name} changed: {'values' if different else 'encoding or order'}")
    print(name, sha(path), flush=True)


def rebuild(root):
    from retaliation_composition import comparisons
    from retaliation_predict import commit, verify_lock

    # No 2025 choices, later BACI releases, or subsequent outcomes are needed here.
    print("Rebuilding the two vintage scores", flush=True)
    stamp, records = commit(root)
    verify_lock(stamp, records)
    from retaliation_lists import orders
    from retaliation_mirror_plan import queries
    from retaliation_plan import verify_plan
    from retaliation_timing import verify_timing

    print(
        "Verified the prediction seal. Canadian historical lines verified against law",
        history.verify(root),
        flush=True,
    )
    maps, rates = orders(root)
    pairs, requests = verify_plan(records, maps)
    verify_timing(pairs)
    require(len(list(queries(pairs))) == 24, "Mirror queries")
    confirm("choice", comparisons(records, maps))

    from retaliation_mirror import report
    from retaliation_results import adverse, customs
    from retaliation_revision import audit

    confirm("revisions", audit(root, records, maps))
    confirm("falsifiers", adverse(records, maps))
    impact, imports = customs(root, records, maps, rates, pairs, requests)
    confirm("impact", impact)
    confirm("mirror", report(root, pairs, imports, maps))
    from retaliation_access import comparison
    from retaliation_shortlist import compare

    confirm("shortlist", compare(root, records, maps))
    confirm("access", comparison(root, records, maps, rates, pairs, imports, impact))
    from retaliation_audit import september
    from retaliation_beef_plan import confirm as verify_beef

    print(
        "Canadian March 13 items removed in September and additional exclusions",
        *september(root / LOCAL),
        flush=True,
    )
    codes, reporters = verify_beef(root, records, maps, pairs)
    partners = beef.report(root, codes, reporters, imports)
    confirm("partners", partners)
    confirm("alignment", arrivals.reconciliation(root, codes, reporters, partners))
    from retaliation_robust import extra

    preference, scope, menus, scenarios = extra(root, records, maps, rates)
    confirm("preference", preference)
    confirm("scope", scope)
    confirm(
        "mobility",
        mobility.report(root, menus, scenarios, requests, imports, records, maps, rates, impact),
    )


def run(root=None):
    if root is not None:
        rebuild(root)
    data = quick()
    files = ledger()
    require(len(files) == 252, "Unexpected number of source files")
    print(
        len(files),
        "source paths,",
        len({v["sha256"] for v in files.values()}),
        "distinct hashes,",
        sum(x["bytes"] for x in files.values()),
        "bytes",
    )
    print("Ten commitments and", len(data), "reports checked")
    for case in ("both", "canada"):
        result = data["choice"]["composition"]["2023"][case]
        print(
            case,
            "sales and physical",
            *(f"{result[g]['selected']}/{result[g]['eligible']}" for g in ("sales", "physical")),
        )
    print("Verified raw replay" if root else "Public aggregates only")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    args = cli.add_mutually_exclusive_group()
    args.add_argument(
        "--root", type=Path, help="Base with tariff-test/v1 and retaliation-transfer/v1"
    )
    args.add_argument(
        "--pin-spec", action="store_true", help="Print an input specification for integration"
    )
    options = cli.parse_args()
    if options.pin_spec:
        print(json.dumps(specification(), indent=2))
    else:
        run(options.root)
