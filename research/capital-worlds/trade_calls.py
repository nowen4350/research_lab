"""Freeze the signs, units, thresholds and handling of unknown support before scoring."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = (
    "China exports more items than imports",
    "China exports more kg than imports",
    "China import kg below twice US import kg",
    "Japan share of Chinese import kg above 25 percent",
    "Japan share of US import kg above 25 percent",
    "China share of US import kg below 15 percent",
    "Both Japanese export mirrors within 20 percent of recipient kg",
)


def seal():
    payload = {
        "files": {
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("trade-plan.md", "trade_calls.py")
        },
        "predictions": NAMES,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return json.loads(json.dumps({**payload, "prediction_sha256": hashlib.sha256(raw).hexdigest()}))


def judge(value):
    def test(inputs, rule, denominators=()):
        if any(x is None for x in inputs) or any(inputs[i] <= 0 for i in denominators):
            return "open"
        return "pass" if rule(*inputs) else "fail"

    out = []
    for unit in ("qty", "netWgt"):
        out.append(test([value(156, d, 0, unit) for d in "XM"], lambda x, m: x > m))
    cn, us = [value(i, "M", 0, "netWgt") for i in (156, 842)]
    out.append(test([cn, us], lambda c, u: c < 2 * u, [1]))
    japan = [value(i, "M", 392, "netWgt") for i in (156, 842)]
    for share, total in zip(japan, (cn, us), strict=True):
        out.append(test([share, total], lambda s, t: 4 * s > t, [1]))
    out.append(test([value(842, "M", 156, "netWgt"), us], lambda s, t: 20 * s < 3 * t, [1]))
    exports = [value(392, "X", i, "netWgt") for i in (156, 842)]
    out.append(
        test(
            japan + exports,
            lambda c, u, x, y: 5 * abs(x - c) <= c and 5 * abs(y - u) <= u,
            (0, 1),
        )
    )
    return dict(zip(NAMES, out, strict=True))


if __name__ == "__main__":
    print(json.dumps(seal(), indent=2))
