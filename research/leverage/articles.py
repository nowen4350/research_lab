"""Historical locked count test. Imports and exports are separate estimands."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREDICTION = (
    "June-July 2025 below 70% of June-July 2024, "
    "and September-October 2025 at least 80% of September-October 2024."
)
SERIES = (
    "https://comtradeapi.un.org/public/v1/preview/C/M/HS?period={}"
    "&reporterCode=842&cmdCode=850511&flowCode=M&partnerCode=0,156&includeDesc=true"
)


def lock():
    return {
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "series": SERIES,
        "sha256": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("articles.py", "articles-protocol.md")
        },
    }


def counts(doc, month):
    if not doc or doc["count"] != len(doc["data"]) or doc.get("error"):
        raise ValueError("Invalid response")
    result = {}
    for r in doc["data"]:
        fields = {
            "typeCode": "C",
            "freqCode": "M",
            "reporterCode": 842,
            "partner2Code": 0,
            "flowCode": "M",
            "customsCode": "C00",
            "motCode": 0,
            "period": str(month),
            "cmdCode": "850511",
            "classificationCode": "H6",
        }
        p = r["partnerCode"]
        if p not in {0, 156} or p in result or any(r[k] != v for k, v in fields.items()):
            raise ValueError("Wrong series")
        u = r["altQty"]
        if (
            u is None
            or r["altQtyUnitCode"] != 5
            or r["altQtyUnitAbbr"] != "u"
            or r["isAltQtyEstimated"] is not False
        ):
            u = None
        elif u < 0 or u != int(u):
            raise ValueError("Invalid count")
        result[p] = int(u) if u is not None else None
    world, cn = result.get(0), result.get(156)
    if world is not None and cn is not None and world < cn:
        raise ValueError("Negative residual")
    return cn, world


def score(series, year=2025):
    def total(y, m):
        values = [series.get(str(100 * y + i)) for i in [m, m + 1]]
        return None if None in values else sum(values)

    def leg(m, judge):
        a, b = total(year - 1, m), total(year, m)
        if not a or b is None:
            return "open"
        return "passes" if judge(a, b) else "fails"

    x = leg(6, lambda a, b: 10 * b < 7 * a)
    y = leg(9, lambda a, b: 5 * b >= 4 * a)
    joint = "fails" if "fails" in (x, y) else "open" if "open" in (x, y) else "passes"
    return {"fall": x, "recovery": y, "joint": joint}


def test_counts():
    series = {
        "202406": 3,
        "202407": 7,
        "202506": 4,
        "202507": 2,
        "202409": 4,
        "202410": 6,
        "202509": 6,
        "202510": 2,
    }
    assert score(series)["joint"] == "passes"
    assert score(series | {"202506": 5})["joint"] == "fails"
    assert score(series | {"202509": None})["joint"] == "open"
    assert score(series | {"202507": None, "202510": 1})["joint"] == "fails"
    assert lock() == json.loads((HERE / "articles-lock.json").read_bytes())


if __name__ == "__main__":
    print(json.dumps(lock(), indent=2))
