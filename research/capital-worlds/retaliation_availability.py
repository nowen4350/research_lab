"""Only archived, released periods can contribute evidence."""

import json

from retaliation_data import HERE
from retaliation_inputs import LOCAL, check
from retaliation_plan import MONTHS, YEARS
from retaliation_timing import verify_timing

SUPPLEMENT = HERE / "retaliation-supplement.json"
CATALOGS = {
    "156-A": "china-annual",
    "156-M": "china-month",
    "124-A": "ca-annual",
    "124-M": "ca-month",
    "156-lines": "china-lines",
    "156-lines-month": "china-tar-month",
}


def supplement(root):
    docs = json.loads(SUPPLEMENT.read_bytes())["documents"]
    check(root / LOCAL, list(docs), docs)
    return docs


def catalog(path, market):
    obj = json.loads((path / (CATALOGS[market] + ".json")).read_bytes())
    country, unit = market.split("-", 1)
    monthly = unit in ("M", "lines-month")
    if obj.get("error") or not 0 < len(obj["data"]) == obj["count"] < 500:
        raise ValueError("Invalid release catalog")
    stamps = {}
    for r in obj["data"]:
        date = r["period"]
        if (
            date in stamps
            or r["typeCode"] != "C"
            or r["freqCode"] != ("M" if monthly else "A")
            or r["reporterCode"] != int(country)
            or r["firstReleased"] > r["lastReleased"]
        ):
            raise ValueError("Unexpected source or duplicate period")
        if date in (MONTHS if monthly else YEARS):
            if (
                r["classificationCode"] != "H6"
                or not r["isOriginalClassification"]
                or not r["totalRecords"]
            ):
                raise ValueError("Unexpected release dimensions")
            if market == "156-lines" and date == 2024 and r["lengthCmdCode"] != 8:
                raise ValueError("National items unavailable")
        stamps[date] = [r["firstReleased"][:10], r["lastReleased"][:10]]
    return stamps


def available(root, pairs, requests):
    """Do not recode an unpublished month as an observed month with zero imports."""
    supplement(root)
    plans = {**requests, **verify_timing(pairs)}
    available_requests = {}
    checks = {}
    for market in CATALOGS:
        stamps = catalog(root / LOCAL, market)
        if market in plans:
            dates, codes = plans[market]
        else:
            dates = MONTHS if market.endswith("month") else YEARS
        present = [d for d in dates if d in stamps]
        absent = sorted(set(dates) - set(present))
        if absent != (
            [d for d in MONTHS if d >= 202501] if market in ("156-M", "156-lines-month") else []
        ):
            raise ValueError("Revisit changed data coverage")
        if market in plans:
            available_requests[market] = present, codes
        checks[market] = {
            "latest": max(stamps),
            "requested_periods": len(dates),
            "unavailable": absent,
            "releases": {str(d): stamps[d] for d in present},
        }
    return available_requests, checks
