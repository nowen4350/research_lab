"""Commit an export-side falsifier before retrieving its observations."""

import json

from retaliation_data import CN, HERE, digest, sha
from retaliation_plan import LOCK, MONTHS
from trade_signal_data import US

MIRROR = HERE / "retaliation-mirror-lock.json"
HK = 344
WINDOWS = {
    "jan": [1],
    "march": [3],
    "jun_oct": [6, 7, 8, 9, 10],
    "nov_dec": [11, 12],
    "year": list(range(1, 13)),
}
BASE = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"


def roster(pairs):
    locked = json.loads(LOCK.read_bytes())
    chosen = pairs["cn"]
    codes = sorted(k for p in chosen for k in p)
    if (
        digest(chosen) != locked["matched"]["cn"]["sha256"]
        or digest(codes) != locked["requests"]["156-M"]["sha256"]
    ):
        raise ValueError("Changed China pair list")
    if len(codes) != len(set(codes)) or not len(codes) == 106:
        raise ValueError("Mirror sample")
    methods = (LOCK.name, "retaliation-mirror.md", "retaliation_mirror_plan.py")
    return {
        "files": {k: sha(HERE / k) for k in methods},
        "periods": MONTHS,
        "products": len(codes),
        "windows": WINDOWS,
        "reporter": US,
        "partners": [0, CN, HK],
        "flow": "X",
        "codes_sha256": digest(codes),
        "pairs_sha256": digest(chosen),
    }, codes


def queries(pairs):
    seal, codes = roster(pairs)
    if seal != json.loads(MIRROR.read_bytes()):
        raise ValueError("Changed US monthly plan")
    for month in MONTHS:
        url = (
            f"{BASE}?period={month}&reporterCode={US}&cmdCode={','.join(codes)}"
            f"&flowCode=X&partnerCode=0,{CN},{HK}&includeDesc=true"
        )
        yield f"{US}-M-{month}-0000-{len(codes):03}.json", url, month, codes
