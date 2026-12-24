"""Frozen primary decision on one customs statistic."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREDICTION = "US 2025 HS 290342 China partner fraction of net kg is strictly below 1%."
URL = (
    "https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025"
    "&reporterCode=842&cmdCode=290342&flowCode=M&includeDesc=true"
)


def locked():
    return {
        "url": URL,
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            file: hashlib.sha256((HERE / file).read_bytes()).hexdigest()
            for file in ["customs-protocol.md", "customs.py"]
        },
    }


def validate(row, year, code):
    common = {
        "typeCode": "C",
        "freqCode": "A",
        "reporterCode": 842,
        "partner2Code": 0,
        "flowCode": "M",
        "customsCode": "C00",
        "motCode": 0,
        "period": str(year),
        "refYear": year,
        "cmdCode": code,
    }
    if any(row.get(k) != v for k, v in common.items()) or type(row.get("partnerCode")) is not int:
        raise ValueError("Unexpected series")


def grade(doc):
    rows = doc["data"]
    if len(rows) != doc["count"] or not 0 < len(rows) < 500:
        raise ValueError("Coverage")
    weights = {}
    missing = estimated = 0
    for r in rows:
        validate(r, 2025, "290342")
        code = r["partnerCode"]
        if code in weights:
            raise ValueError("Duplicate partner")
        missing += r["netWgt"] is None
        estimated += r["isNetWgtEstimated"] is not False
        kg = Decimal(str(r["netWgt"] or 0))
        if kg < 0 or not kg.is_finite():
            raise ValueError("Invalid net mass")
        weights[code] = kg
    gap = sum(weights.values()) - 2 * weights.get(0, 0)
    ok = not (missing or estimated) and weights.get(0, 0) > 0 and 156 in weights and abs(gap) <= 1
    decision = "open"
    if ok:
        decision = "passes" if 100 * weights[156] < weights[0] else "fails"
    return {
        "rows": len(rows),
        "missing": missing,
        "estimated": estimated,
        "cn_kg": str(weights.get(156, "missing")),
        "world_kg": str(weights.get(0, "missing")),
        "partner_gap_kg": str(gap),
        "result": decision,
    }


if __name__ == "__main__":
    print(json.dumps(locked(), indent=2))
