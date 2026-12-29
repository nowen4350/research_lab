"""Partner balances within fresh and frozen bovine meat. All arithmetic stays within HS6."""

import json
from collections import Counter
from decimal import Decimal

from retaliation_beef_plan import API, PARTNERS, request, series
from retaliation_data import CN, HERE
from retaliation_observations import document, parse
from retaliation_score import rate
from trade_signal_data import US

DIR = "retaliation-transfer/v1/beef"
LEDGER = HERE / "retaliation-beef-inputs.json"


def queries(codes, reporters):
    for i, f, dates in series(codes, reporters):
        for t in dates:
            name, url = request(codes, i, f, [t])
            yield name, url, i, f, t


def manifest(root, codes, reporters):
    return {
        "retrieved": "2026-12-29",
        "endpoint": API,
        "documents": {
            name: document(root / DIR / name, url) for name, url, *_ in queries(codes, reporters)
        },
    }


def read(root, codes, reporters):
    if manifest(root, codes, reporters) != json.loads(LEDGER.read_bytes()):
        raise ValueError("Changed trade records")
    result = {}
    info = {}
    for name, _url, i, f, t in queries(codes, reporters):
        file = root / DIR / name
        partners = (
            PARTNERS
            if f == "X"
            else {r["partnerCode"] for r in json.loads(file.read_bytes())["data"]}
        )
        # Argentina still reports HS17 in 2023. Membership requires the stable bridge.
        edition = "H5" if (i, t) == (32, 2023) else "H6"
        rows = parse(file, i, t, codes, flow=f, partners=partners, classification=edition)
        label = (
            "buyer" if i == CN else "suppliers" if i != US else "monthly_us" if t > 10000 else "us"
        )
        tally = info.setdefault(label, Counter())
        tally["files"] += 1
        for r in rows:
            key = (i, t, r["cmdCode"], r["partnerCode"])
            if key in result:
                raise ValueError("Nonunique observation")
            result[key] = r
            tally["records"] += 1
            tally["estimated"] += int(r["isNetWgtEstimated"])
            tally["missing"] += int(not r["netWgt"])
            tally["alternative_kg"] += int(
                r["altQtyUnitAbbr"] == "kg" and not r["isAltQtyEstimated"] and bool(r["altQty"])
            )
    return result, {k: dict(v) for k, v in info.items()}


def balance(market):
    """Only close a missing reported origin at zero when all three totals add exactly."""
    if not {0, US} <= market.keys() or len(market) < 3:
        raise ValueError("Missing total or partner")
    for i, r in market.items():
        if not (
            r["isReported"] == (i != 0)
            and r["isAggregate"] == (i == 0)
            and not r["isNetWgtEstimated"]
            and not r["isAltQtyEstimated"]
            and r["altQtyUnitAbbr"] == "kg"
            and r["netWgt"] == r["altQty"] > 0
        ):
            raise ValueError("Expected unestimated reported weights")
    for field in ("netWgt", "primaryValue", "altQty"):
        if market[0][field] != sum(r[field] for i, r in market.items() if i):
            raise ValueError("Unbalanced origins")
    return {i: r["netWgt"] for i, r in market.items()}


def within(base, end, reporters):
    a, b = map(balance, (base, end))
    others = (a.keys() | b.keys()) - {0, US}
    changes = {i: b.get(i, 0) - a.get(i, 0) for i in others}
    g = sum(changes.values())
    d = a[US] - b[US]
    if g - d != b[0] - a[0]:
        raise ValueError("Broken conservation")
    falling = 10 * d >= 3 * a[US]
    lost = d if falling else Decimal(0)
    us_price = base[US]["primaryValue"] / a[US]
    out = Counter(
        initial=a[0],
        final=b[0],
        us_initial=a[US],
        us_final=b[US],
        outside_initial=a[0] - a[US],
        outside_final=b[0] - b[US],
        outside_change=g,
        gross_up=sum(max(0, v) for v in changes.values()),
        gross_down=sum(max(0, -v) for v in changes.values()),
        incumbent_change=sum(v for i, v in changes.items() if i in reporters),
        entry=sum(b[i] for i in others if i not in a),
        exit=sum(a[i] for i in others if i not in b),
        event_loss=lost,
        full=int(falling and g >= d),
        losses=int(falling),
    )
    out["net_clipped"] = min(lost, max(0, g))
    out["gross_clipped"] = min(lost, out["gross_up"])
    out["loss_index"] = base[US]["primaryValue"] * lost / a[US]
    out["fill_index"] = base[US]["primaryValue"] * out["net_clipped"] / a[US]
    for tag, upper in [("continuing", None), ("broad", Decimal(2)), ("close", Decimal("1.25"))]:
        group = {i for i in others if i in a and i in b}
        if upper is not None:
            group = {
                i for i in group if 1 / upper <= base[i]["primaryValue"] / a[i] / us_price <= upper
            }
        change = sum(changes[i] for i in group)
        out[tag + "_base"] = sum(a[i] for i in group)
        out[tag + "_change"] = change
        out[tag + "_clipped"] = min(lost, max(0, change))
    return out


def origin_report(data, codes, reporters, imports):
    markets = {}
    checks = 0
    for year in (2023, 2024, 2025):
        for k in codes:
            market = {j: r for (i, t, p, j), r in data.items() if i == CN and t == year and p == k}
            for j in (0, US):
                original = imports[CN, year, k, j]
                if any(
                    market[j][q] != original[q]
                    for q in (
                        "primaryValue",
                        "netWgt",
                        "altQty",
                        "isNetWgtEstimated",
                        "isAltQtyEstimated",
                    )
                ):
                    raise ValueError("Incompatible China records")
                checks += 1
            markets[year, k] = market
    result = {"matched_aggregates": checks}
    for y in (2023, 2024):
        counts = Counter()
        for k in codes:
            # Counter addition drops negatives, which are essential in this comparison.
            counts.update(within(markets[y, k], markets[y + 1, k], reporters[1:]))
        report = {f: int(counts[f]) for f in ("losses", "full")}
        report["tonnes"] = {
            f: round(float(v / 1000), 3)
            for f, v in counts.items()
            if f not in {"full", "losses", "loss_index", "fill_index"}
        }
        report["pre_value_fill"] = rate(float(counts["fill_index"]), float(counts["loss_index"]))
        for name in ("gross", "net", "continuing", "broad", "close"):
            report[name + "_fraction"] = rate(
                float(counts[name + "_clipped"]), float(counts["event_loss"])
            )
        for tag in ("continuing", "broad", "close"):
            report[tag + "_base_share"] = rate(
                float(counts[tag + "_base"]), float(counts["outside_initial"])
            )
        loss = counts["us_initial"] - counts["us_final"]
        report["pool_fraction"] = (
            rate(float(min(loss, max(0, counts["outside_change"]))), float(loss))
            if loss > 0
            else None
        )
        result[str(y + 1)] = report
    return result


def report(root, codes, reporters, imports):
    from retaliation_exports import exports

    data, info = read(root, codes, reporters)
    return {
        "inputs": info,
        "origins": origin_report(data, codes, reporters, imports),
        "exporters": exports(data, codes, reporters),
    }
