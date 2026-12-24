import json

import pytest
from customs import HERE, grade, locked


def row(code, x):
    return {
        "typeCode": "C",
        "freqCode": "A",
        "reporterCode": 842,
        "partner2Code": 0,
        "flowCode": "M",
        "customsCode": "C00",
        "motCode": 0,
        "period": "2025",
        "refYear": 2025,
        "cmdCode": "290342",
        "partnerCode": code,
        "netWgt": x,
        "isNetWgtEstimated": False,
    }


def test_registry():
    assert locked() == json.loads((HERE / "customs-lock.json").read_text())


def test_cutoff():
    data = {"count": 3, "data": [row(0, 1000), row(156, 10), row(9, 990)]}
    assert grade(data)["result"] == "fails"
    data["data"][1]["netWgt"] = 9
    assert grade(data)["result"] == "passes"
    data["data"][1]["netWgt"] = 7
    assert grade(data)["result"] == "open"
    data["data"][1] = row(156, 9) | {"isNetWgtEstimated": True}
    assert grade(data)["result"] == "open"
    data["data"][1] = row(9, 9)
    with pytest.raises(ValueError):
        grade(data)
