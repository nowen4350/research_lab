"""Read aggregate baseline tables with pinned source identities and dates."""

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

from cohort_claims import Table

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evidence-frontier"))
try:
    from registry import FILTER, SEARCHES, request, retrieve
finally:
    sys.path.pop(0)

FIELDS = "NCTId,LastUpdatePostDate,BaselineCharacteristicsModule"
SECTION = "Sex: Female, Male"
STAMP = "2026-12-16T10:00:05"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def frame(registry):
    if (
        registry["version"]["dataTimestamp"] != STAMP
        or registry["filter"] != FILTER
        or registry["rules"]["biliary"] != SEARCHES["biliary"]
    ):
        raise ValueError("Use the fixed study frame")
    trials = registry["studies"]["biliary"]
    dates = {}
    for key, study in trials.items():
        p = study["protocolSection"]
        if (
            p["identificationModule"]["nctId"] != key
            or not re.fullmatch("NCT[0-9]{8}", key)
            or p["designModule"]["designInfo"]["allocation"] != "RANDOMIZED"
        ):
            raise ValueError("Unexpected trial identity or allocation")
        if study["hasResults"]:
            dates[key] = p["statusModule"]["lastUpdatePostDateStruct"]["date"]
    if (len(trials), len(dates)) != (355, 45):
        raise ValueError("Unexpected study frame size")
    return dates


def capture(dates, get=request):
    version = get("version")
    studies = retrieve(
        {"filter.ids": ",".join(sorted(dates))}, get, randomized=False, fields=FIELDS
    )
    if version != get("version") or studies.keys() != dates.keys():
        raise ValueError("Registry changed or response incomplete")
    result = dict(
        version=version,
        fields=FIELDS,
        dates=dates,
        studies=[studies[key] for key in sorted(studies)],
    )
    validate(result)
    return result


def identity(study):
    return study["protocolSection"]["identificationModule"]["nctId"]


def validate(data):
    keys = [identity(s) for s in data["studies"]]
    if (
        not keys
        or data["fields"] != FIELDS
        or len(keys) != len(set(keys))
        or set(keys) != data["dates"].keys()
        or not data["version"]["dataTimestamp"]
    ):
        raise ValueError("Unexpected or duplicated source")


class Exclude(ValueError):
    """Count eligibility failures separately from unexpected input errors."""


def only(rows, reason):
    values = list(rows)
    if len(values) != 1:
        raise Exclude(reason)
    return values[0]


def integer(rows, group, reason):
    raw = only((r.get("value") for r in rows if r["groupId"] == group), reason)
    if not isinstance(raw, str) or not re.fullmatch("[0-9]+", raw):
        raise Exclude(reason)
    return int(raw)


def baseline(study, date):
    key = identity(study)
    actual = study["protocolSection"]["statusModule"]["lastUpdatePostDateStruct"]["date"]
    if actual != date:
        raise Exclude("update_date_changed")
    data = study.get("resultsSection", {}).get("baselineCharacteristicsModule", {})
    group = only(
        (g["id"] for g in data.get("groups", []) if g.get("title") == "Total"),
        "no_unique_total_group",
    )
    den = only(
        (d for d in data.get("denoms", []) if d.get("units") == "Participants"), "denominator"
    )
    n = integer(den["counts"], group, "denominator")
    m = only((r for r in data.get("measures", []) if r["title"] == SECTION), "measure_name")
    if m.get("paramType") != "COUNT_OF_PARTICIPANTS" or m.get("unitOfMeasure") != "Participants":
        raise Exclude("measure_unit")
    rows = [r for cl in m.get("classes", []) for r in cl.get("categories", [])]
    if len(rows) != 2 or {r.get("title") for r in rows} != {"Female", "Male"}:
        raise Exclude("categories")
    counts = {r["title"].lower(): integer(r.get("measurements", []), group, "counts") for r in rows}
    if n == 0 or sum(counts.values()) != n:
        raise Exclude("denominator_mismatch")
    return Table(
        key,
        "baseline",
        "recorded sex",
        n,
        counts,
        f"Baseline characteristics, {SECTION}, Total, updated {date}",
        f"https://clinicaltrials.gov/study/{key}?tab=results",
    )


def pairs(data):
    validate(data)
    excluded = Counter()
    tables = []
    for study in data["studies"]:
        try:
            tables.append(baseline(study, data["dates"][identity(study)]))
        except Exclude as error:
            excluded[str(error)] += 1
    if len(tables) < 10:
        raise ValueError(f"Fewer than five pairs. Exclusions {dict(excluded)}")
    tables.sort(key=lambda t: hashlib.sha256(("lab-cohort-v1/" + t.source).encode()).hexdigest())
    paired = list(zip(tables[::2][: len(tables) // 2], tables[1::2], strict=True))
    return paired, dict(
        requested=len(data["studies"]),
        excluded=dict(sorted(excluded.items())),
        eligible=len(tables),
        unpaired=len(tables) % 2,
        pairs=len(paired),
        registry_frame=STAMP,
        registry_tables=data["version"]["dataTimestamp"],
        source_sha256=digest(data),
        frame_sha256=digest(data["dates"]),
    )


def read(folder):
    with gzip.open(folder / "baseline.json.gz", "rt") as f:
        return json.load(f)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument(
        "--fetch", type=Path, metavar="REGISTRY", help="Opt in to a fresh API request"
    )
    args = parser.parse_args()
    if args.fetch:
        target = args.run / "baseline.json.gz"
        if target.exists():
            parser.error("Keep the original. Choose a fresh directory.")
        data = capture(frame(json.loads(args.fetch.read_bytes())))
        args.run.mkdir(parents=True, exist_ok=True)
        with gzip.open(target, "xt") as f:
            json.dump(data, f, sort_keys=True)
    print(json.dumps(pairs(read(args.run))[1], indent=2))
