"""The panel and loss order specified before comparing the two US outcomes."""

import hashlib
import json
from dataclasses import replace

from stop180_inputs import GOODS, HERE, HORIZON, sha
from stop180_network import Case, Production

SCREEN = HERE / "stop180-screen.json"
LOCK = HERE / "stop180-freeze.json"
# Literal one-to-one matches at the working aggregation. Avoid an invented
# weight to join multiple Census rows or split the chemical industry.
SHORTAGE = {
    "C16": "321",
    "C17": "322",
    "C18": "323",
    "C19": "324",
    "C22": "326",
    "C23": "327",
    "C24": "331",
    "C25": "332",
    "C26": "334",
    "C27": "335",
    "C28": "333",
}
IP = {s: "G" + n for s, n in SHORTAGE.items()} | {
    "C10-12": "G311A2",
    "C29": "G3361T3",
    "C30": "G3364T9",
}
# Dated 2024 trade and material inventories. No surge or reassignment.
REFERENCE = Case()


def digest(table):
    data = json.dumps(table, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def forecast(net, ratings, us, foreign):
    n = len(GOODS)
    u, c = net.areas.index("US"), net.areas.index("CN")
    inputs = net.z[:, :n, u, :n]
    order = 100 * inputs[c].sum(axis=0) / inputs.sum(axis=(0, 1))
    out = {"purchase_share": order}
    for name, case in [
        ("world", REFERENCE),
        ("omit_small", replace(REFERENCE, threshold=0.001)),
        ("direct", replace(REFERENCE, scope="direct")),
    ]:
        path, _, _ = Production(net, ratings, us, foreign, case).run()
        if len(path) * case.step != HORIZON:
            raise ValueError("Incomplete schedule")
        out[name] = 100 * (1 - path.mean(axis=0))
    return {
        code: {k: round(float(row[j]), 6) for k, row in out.items()}
        for j, code in enumerate(GOODS)
        if code in IP
    }


def validate_screen(root, table):
    lock = json.loads(LOCK.read_text())
    for key, expected in lock["files"].items():
        if sha(root / key) != expected:
            raise ValueError(f"Changed input {key}")
    if digest(table) != lock["predictions_sha256"] or table != json.loads(SCREEN.read_text()):
        raise ValueError("The pre-scoring order or levels changed")
