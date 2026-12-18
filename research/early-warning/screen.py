"""Screen a fixed registry query, keeping published results distinct from study design."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evidence-frontier"))
try:
    from registry import FIELDS, SEARCHES, request, retrieve
finally:
    sys.path.pop(0)

QUERY = {
    **SEARCHES["biliary"],
    "query.term": '(ctDNA OR "circulating tumor DNA" OR "circulating tumour DNA" '
    'OR "molecular residual disease" OR "minimal residual disease")',
}
DETAIL = (
    FIELDS
    + ",SecondaryOutcomeMeasure,BriefSummary,ArmGroupLabel,ArmGroupDescription,InterventionName"
)


def fetch(path):
    if path.exists():
        raise FileExistsError("Keep the original snapshot and choose a new name")
    before = request("version")
    studies = retrieve(QUERY, randomized=False, fields=DETAIL)
    if before != request("version"):
        raise ValueError("The registry changed during retrieval")
    data = {"version": before, "query": QUERY, "fields": DETAIL, "studies": studies}
    with path.open("x") as f:
        json.dump(data, f, sort_keys=True)


def screen(data):
    if data["fields"] != DETAIL or data["query"] != QUERY or not data["studies"]:
        raise ValueError("Wrong or empty registry extract")
    counts = Counter()
    randomized = {}
    for key, s in sorted(data["studies"].items()):
        p = s["protocolSection"]
        if key != p["identificationModule"]["nctId"]:
            raise ValueError("Mismatched trial ID")
        design = p["designModule"]
        allocation = design.get("designInfo", {}).get("allocation", "UNSPECIFIED")
        counts[design["studyType"] + "_" + allocation] += 1
        if allocation == "RANDOMIZED":
            citations = p.get("referencesModule", {}).get("references", [])
            randomized[key] = {
                "status": p["statusModule"]["overallStatus"],
                "registry_results": s["hasResults"],
                "arms": len(p.get("armsInterventionsModule", {}).get("armGroups", [])),
                "background_references": sum(r["type"] == "BACKGROUND" for r in citations),
                "other_references": sorted(
                    [r["type"], r.get("pmid", "")] for r in citations if r["type"] != "BACKGROUND"
                ),
            }
    if not randomized:
        raise ValueError("No randomized study designs to examine")
    return {
        "registry": data["version"],
        "query": QUERY,
        "extract_sha256": hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
        "counts": dict(counts),
        "records": sum(counts.values()),
        "randomized": randomized,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--brief", action="store_true", help="show design counts only")
    args = parser.parse_args()
    if args.fetch:
        fetch(args.cache)
    result = screen(json.loads(args.cache.read_bytes()))
    if args.check and result != json.loads((HERE / "registry-results.json").read_bytes()):
        raise ValueError("Registry or query changed. Revisit the arm comparisons.")
    if args.brief:
        print(f"Screened {result['records']} records, {len(result['randomized'])} randomized.")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
