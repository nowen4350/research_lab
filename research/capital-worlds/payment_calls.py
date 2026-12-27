"""Seal sign comparisons on published current payment balances before extraction."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOFTWARE = (44, 56)
CLOUD = (57,)
# Each call tests whether a linear combination is strictly positive.
# Entries give coefficient, geography, export lines and whether to subtract imports.
W, C = "All countries", "China"
NET = (1, W, SOFTWARE, True)
RUN = (1, W, CLOUD, True)
CALLS = {
    "world_software": [NET],
    "china_software": [(1, C, SOFTWARE, True)],
    "china_below_five": [NET, (-20, C, SOFTWARE, True)],
    "distribution_over_end_user": [(1, W, (44,), True), (-1, W, (56,), True)],
    "affiliated_receipts": [
        (1, "Affiliated", SOFTWARE, False),
        (-1, "Unaffiliated", SOFTWARE, False),
    ],
    "world_cloud": [RUN],
    "doubling_short": [(999, W, SOFTWARE, True), (-1000, W, CLOUD, True)],
    "japan_over_india": [(1, "Japan", SOFTWARE, True), (-1, "India", SOFTWARE, True)],
}
REQUIRES = {
    "china_below_five": ["world_software"],
    "doubling_short": ["world_software", "world_cloud"],
}


def judge(interval):
    out = {}
    for key, formula in CALLS.items():
        score = interval(formula)
        if score is None or any(out[k] != "pass" for k in REQUIRES.get(key, ())):
            answer = "open"
        elif score[0] > 0:
            answer = "pass"
        elif score[1] <= 0:
            answer = "fail"
        else:
            answer = "open"
        out[key] = answer
    return out


def receipt():
    prediction = {
        "files": {
            p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
            for p in ("payment_calls.py", "payments-plan.md")
        },
        "calls": CALLS,
        "requires": REQUIRES,
    }
    raw = json.dumps(prediction, sort_keys=True, separators=(",", ":")).encode()
    return json.loads(
        json.dumps({**prediction, "prediction_sha256": hashlib.sha256(raw).hexdigest()})
    )


if __name__ == "__main__":
    print(json.dumps(receipt(), indent=2))
