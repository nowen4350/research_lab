"""Select suppliers only on 2023 flows, before opening their individual series."""

import json
from collections import Counter

from retaliation_data import CN, HERE, TRADE, digest, panel, sha
from retaliation_inputs import LOCAL
from retaliation_mirror_plan import HK
from retaliation_plan import MONTHS, YEARS
from retaliation_score import join, menu
from trade_signal_data import US

LOCK = HERE / "retaliation-beef-lock.json"
RULES = (
    "retaliation-beef.md",
    "retaliation_beef_plan.py",
    "retaliation-lock.json",
    "retaliation-flow-lock.json",
    "retaliation-access.json",
)
PARTNERS = [0, CN, HK]
WINDOWS = {"before": [1, 2], "spring": [3, 4, 5], "summer": [6, 7, 8, 9, 10], "end": [11, 12]}
API = "https://comtradeapi.un.org/public/v1/preview/C/"


def largest(data, codes, count=5):
    if not codes or count < 1 or len(codes) != len(set(codes)):
        raise ValueError("Invalid product sample")
    kg = Counter()
    for k in codes:
        for i, r in data[k].outside.items():
            if i in {0, CN, US}:
                raise ValueError("Not an outside seller")
            if r.kg:
                kg[i] += r.kg
    if len(kg) < count:
        raise ValueError("No adequate seller roster")
    return sorted(kg, key=lambda i: (-kg[i], i))[:count]


def scope(root, records, maps, pairs):
    selected = [
        r
        for r in menu(join(records, maps, "both"), "both")
        if r["chosen"] and r["family"] in {"0201", "0202"}
    ]
    codes = sorted(r["hs"] for r in selected)
    if len(codes) != 4 or set(codes) & {k for pair in pairs["cn"] for k in pair}:
        raise ValueError("Changed or previously mirrored sample")
    markets, _ = panel(root / LOCAL / TRADE)
    largest_five = largest(markets[CN][2023], codes)
    stamp = {
        "methods": {k: sha(HERE / k) for k in RULES},
        "goods": len(codes),
        "goods_sha256": digest(codes),
        "dated_rows_sha256": digest(selected),
        "outside_suppliers": len(largest_five),
        "suppliers_sha256": digest(largest_five),
        "annual": YEARS,
        "us_monthly": MONTHS,
        "windows": WINDOWS,
        "destinations": PARTNERS,
    }
    return stamp, codes, [US, *largest_five]


def confirm(root, records, maps, pairs):
    stamp, codes, reporters = scope(root, records, maps, pairs)
    if stamp != json.loads(LOCK.read_bytes()):
        raise ValueError("Wrong beef sample")
    return codes, reporters


def series(codes, reporters):
    if len(set(codes)) != 4 or len(set(reporters)) != 6 or reporters[0] != US:
        raise ValueError("New request sample")
    for t in YEARS:
        yield CN, "M", [t]
    for i in reporters:
        yield i, "X", YEARS
    for y in (2024, 2025):
        yield US, "X", [t for t in MONTHS if t // 100 == y]


def request(codes, i, f, periods):
    if not periods or (i == CN and f != "M") or (i != CN and f != "X"):
        raise ValueError("Invalid flow or empty period")
    unit = "A" if periods[0] < 10000 else "M"
    if len(periods) != len(set(periods)) or any(
        (t in YEARS) != (unit == "A") or t not in YEARS + MONTHS for t in periods
    ):
        raise ValueError("Wrong periods")
    name = f"beef-{i}-{periods[0]}-{periods[-1]}.json"
    url = (
        f"{API}{unit}/HS?period="
        + ",".join(map(str, periods))
        + f"&reporterCode={i}&cmdCode="
        + ",".join(codes)
        + f"&flowCode={f}"
    )
    if f == "X":
        url += "&partnerCode=" + ",".join(map(str, PARTNERS))
    return name, url + "&includeDesc=true"
