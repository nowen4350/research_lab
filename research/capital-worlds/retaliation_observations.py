"""Offline UN Comtrade preview checks. The private query roster comes from the flow lock."""

import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal

from retaliation_data import HERE, sha
from retaliation_timing import SIZE
from trade_signal_data import US

LEDGER = HERE / "retaliation-customs.json"
FLOW_DIR = "retaliation-transfer/v1/flows"
URL = "https://comtradeapi.un.org/public/v1/preview/C/"
BATCH = {"156-A": 210, "124-A": 210, "156-M": 210, "124-M": SIZE}


def queries(requests):
    """Exact URL templates identify requested codes and dates even when a route is absent."""
    for market, (periods, codes) in requests.items():
        reporter, freq = market.split("-")
        size = BATCH[market]
        if (
            not periods
            or not codes
            or len(periods) != len(set(periods))
            or codes != sorted(set(codes))
        ):
            raise ValueError("Empty or repeated requests")
        for start in range(0, len(codes), size):
            group = codes[start : start + size]
            for period in periods:
                label = f"{market}-{period}-{start:04}-{len(group):03}.json"
                address = (
                    f"{URL}{freq}/HS?period={period}&reporterCode={reporter}"
                    f"&cmdCode={','.join(group)}&flowCode=M&partnerCode=0,842&includeDesc=true"
                )
                yield label, address, int(reporter), period, group


def urlhash(address):
    return hashlib.sha256(address.encode("ascii")).hexdigest()


def document(f, address):
    return {"query_sha256": urlhash(address), "bytes": f.stat().st_size, "sha256": sha(f)}


def propose(path, requests):
    return {
        "retrieved": "2026-12-29",
        "endpoint": URL,
        "codes_per_request": BATCH,
        "documents": {name: document(path / name, u) for name, u, *_ in queries(requests)},
    }


def parse(f, reporter, period, group, *, flow="M", partners=(0, US), classification="H6"):
    obj = json.loads(f.read_bytes(), parse_float=Decimal)
    data = obj["data"]
    if obj.get("error") or not isinstance(data, list) or not 0 < len(data) == obj["count"] < 500:
        raise ValueError("Empty or potentially truncated Comtrade response")
    seen = set()
    for r in data:
        partner = r["partnerCode"]
        key = (r["cmdCode"], partner)
        if key in seen:
            raise ValueError("Repeated Comtrade flow")
        seen.add(key)
        freq = "A" if period < 10000 else "M"
        if not (
            r["typeCode"] == "C"
            and r["freqCode"] == freq
            and r["flowCode"] == flow
            and r["customsCode"] == "C00"
            and r["motCode"] == r["partner2Code"] == 0
            and int(r["period"]) == period
            and r["reporterCode"] == reporter
            and partner in partners
            and r["cmdCode"] in group
            and r["aggrLevel"] == 6
            and r["classificationCode"] == classification
            and r["isOriginalClassification"] is True
            and r["primaryValue"] > 0
        ):
            raise ValueError("Unexpected Comtrade dimensions or value")
        if type(r["isNetWgtEstimated"]) is not bool or type(r["isAltQtyEstimated"]) is not bool:
            raise ValueError("Missing estimation flags")
    return data


def read_flows(root, requests, ledger=None):
    if ledger is None:
        ledger = json.loads(LEDGER.read_bytes())
    if ledger["endpoint"] != URL or ledger["codes_per_request"] != BATCH:
        raise ValueError("Unexpected endpoint")
    data = {}
    observed = set()
    summary = defaultdict(Counter)
    for name, url, reporter, period, group in queries(requests):
        f = root / FLOW_DIR / name
        if document(f, url) != ledger["documents"].get(name):
            raise ValueError("Changed Comtrade release", name)
        observed.add(name)
        totals = summary[name[:5]]
        totals["files"] += 1
        totals["requested_products"] += len(group)
        rows = parse(f, reporter, period, group)
        for r in rows:
            i = r["partnerCode"]
            k = reporter, period, r["cmdCode"], i
            if k in data:
                raise ValueError("Repeated observation")
            data[k] = r
            totals["rows"] += 1
            totals["us"] += int(i == US)
            totals["reported_us"] += int(i == US and r["isReported"])
            totals["aggregated"] += int(r["isAggregate"])
            totals["weight_missing"] += int(not r["netWgt"])
            totals["weight_estimated"] += int(r["isNetWgtEstimated"])
            totals["alternate_kg"] += int(
                bool(r["altQty"]) and r["altQtyUnitAbbr"] == "kg" and not r["isAltQtyEstimated"]
            )
    if not data or observed != set(ledger["documents"]):
        raise ValueError("Incomplete flow roster")
    return data, {k: dict(v) for k, v in summary.items()}


def quantity(record, mode):
    if mode not in {"main", "zero", "any_size", "alt", "unestimated"}:
        raise ValueError("Unexpected measurement")
    if mode == "alt":
        if record["altQtyUnitAbbr"] != "kg" or record["isAltQtyEstimated"]:
            return None
        q = record["altQty"]
    else:
        if mode == "unestimated" and record["isNetWgtEstimated"]:
            return None
        q = record["netWgt"]
    if q is None or q <= 0:
        return None
    return Decimal(q)


def totals(data, buyer, code, periods, mode="main", terminal=False):
    """Return USD, US kg and all other kg. Never borrow across dates."""
    if not periods or len(periods) != len(set(periods)):
        raise ValueError("Bad interval")
    values = us = other = Decimal(0)
    for p in periods:
        world = data.get((buyer, p, code, 0))
        origin = data.get((buyer, p, code, US))
        if world is None:
            return "missing_world"
        w = quantity(world, mode)
        if w is None:
            return "missing_weight"
        if origin is None:
            if not (mode == "zero" and terminal):
                return "missing_us"
            qty = Decimal(0)
        else:
            qty = quantity(origin, mode)
            if qty is None:
                return "missing_weight"
            values += origin["primaryValue"]
        if w + 1 < qty:
            return "inconsistent"
        us += qty
        other += max(Decimal(0), w - qty)
    return values, us, other


def outcome(data, buyer, code, before, after, mode="main"):
    if not before or len(before) != len(after) or max(before) >= min(after):
        raise ValueError("Period mismatch")
    months = max(before) >= 10000
    if (not months and len(before) != 1) or any(
        b - a != (100 if months else 1) or (months and not 0 < a % 100 <= 12)
        for a, b in zip(before, after, strict=True)
    ):
        raise ValueError("Period mismatch")
    start = totals(data, buyer, code, before, mode)
    if isinstance(start, str):
        return start
    value, u, a = start
    months = 12 if max(before) < 10000 else len(before)
    if mode != "any_size" and (12 * u < 10_000 * months or 12 * value < 100_000 * months):
        return "small"
    end = totals(data, buyer, code, after, mode, True)
    if isinstance(end, str):
        return end
    _, t, b = end
    d = u - t
    g = b - a
    loss = 10 * d >= 3 * u
    full = loss and g >= d
    if full != (loss and (t + b >= u + a)):
        raise ValueError("Unbalanced market")
    return {
        "loss": loss,
        "rise": loss and g > 0,
        "half": loss and 2 * g >= d,
        "full": full,
        "short": loss and not full,
        "outside_up": g > 0,
        "share_change": float(t / (t + b) - u / (u + a)),
    }
