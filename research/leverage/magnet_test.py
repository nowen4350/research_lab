"""Score a reported bilateral mass against the earlier year in the same month."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREDICT = "May 2025 below half of May 2024 and Aug-Sep 2025 at least 80% of Aug-Sep 2024."
PATTERN = (
    "https://comtradeapi.un.org/public/v1/preview/C/M/HS?period={}"
    "&reporterCode=156&cmdCode=850511&flowCode=X&partnerCode=0,842&includeDesc=true"
)


def lock():
    return {
        "prediction": PREDICT,
        "prediction_sha256": hashlib.sha256(PREDICT.encode()).hexdigest(),
        "series": PATTERN,
        "sha256": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("magnet_test.py", "magnets-protocol.md")
        },
    }


def kg(doc, month):
    if doc is None:
        return None
    rows = doc["data"]
    seen = {}
    if doc["count"] != len(rows):
        raise ValueError("Unexpected count")
    for row in rows:
        partner = row["partnerCode"]
        fields = {
            "typeCode": "C",
            "freqCode": "M",
            "reporterCode": 156,
            "partner2Code": 0,
            "flowCode": "X",
            "customsCode": "C00",
            "motCode": 0,
            "period": str(month),
            "cmdCode": "850511",
        }
        if (
            partner in seen
            or partner not in (0, 842)
            or any(row[k] != v for k, v in fields.items())
        ):
            raise ValueError("Series mismatch")
        seen[partner] = row
    item = seen.get(842)
    if not item or item["isNetWgtEstimated"] is not False or item["netWgt"] is None:
        return None
    value = Decimal(str(item["netWgt"]))
    if value < 0 or not value.is_finite():
        raise ValueError("Expected reported kilograms")
    return value


def score(series, year=2025):
    def total(y, months):
        values = [series.get(str(y * 100 + i)) for i in months]
        return None if None in values else sum(values)

    first, late = (5,), (8, 9)

    def leg(months, judge):
        x, y = total(year - 1, months), total(year, months)
        if not x or y is None:
            return "open"
        return "passes" if judge(x, y) else "fails"

    a = leg(first, lambda x, y: 2 * y < x)
    b = leg(late, lambda x, y: 5 * y >= 4 * x)
    result = "fails" if "fails" in (a, b) else "open" if "open" in (a, b) else "passes"
    return {"fall": a, "recovery": b, "joint": result}


def test_score_boundaries():
    d = {"202405": 10, "202505": 5, "202408": 12, "202409": 13, "202508": 10, "202509": 10}
    assert score(d)["joint"] == "fails"
    assert score(d | {"202505": 4})["joint"] == "passes"
    assert score(d | {"202505": 4, "202509": None})["joint"] == "open"
    assert score(d | {"202509": None})["joint"] == "fails"
    assert lock() == json.loads((HERE / "magnets-lock.json").read_bytes())


if __name__ == "__main__":
    print(json.dumps(lock(), indent=2))
