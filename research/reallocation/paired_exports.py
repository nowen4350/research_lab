"""How much of a gain could pass through unchanged within one calendar year?"""

import json
from collections import Counter, defaultdict
from urllib.parse import parse_qs, urlsplit

from offset_lock import HERE
from trade_tape import sha

from data.evidence import anchors


def upstream(root, codes):
    docs = json.loads((HERE / "diversion-files.json").read_bytes())["documents"]
    note = docs.pop("scope.html")
    fed = json.loads((HERE / "files.json").read_bytes())["documents"]["ownership.html"]
    for filename, record in [("ownership.html", fed), ("scope.html", note)]:
        if sha(root / filename) != record["sha256"]:
            raise ValueError("Changed research context")
    anchors(root / "scope.html", note)
    checks = fed["checks"] + [
        {"text": v}
        for v in (
            "11 percent to 25 percent",
            "2020-2023",
            "Export data exclude shipments identified as potential rerouting",
            "same HS 8-digit products within a quarter",
        )
    ]
    anchors(root / "ownership.html", dict(fed, checks=checks))
    requested = set()
    quantities = {}
    seen = set()
    for name, meta in docs.items():
        path = root / name
        if path.stat().st_size != meta["bytes"] or sha(path) != meta["sha256"]:
            raise ValueError(f"Changed upstream input {name}")
        req = parse_qs(urlsplit(meta["url"]).query)
        year = int(req["period"][0])
        keys = set(req["cmdCode"][0].split(","))
        for item in keys:
            if (year, item) in requested:
                raise ValueError("Duplicate request")
            requested.add((year, item))
        obj = json.loads(path.read_bytes())
        if obj.get("error") or not 0 < len(obj["data"]) == meta["rows"] == obj["count"] < 500:
            raise ValueError("Check UN coverage")
        for r in obj["data"]:
            code = r["cmdCode"]
            key = year, code
            if (
                key in seen
                or code not in keys
                or r["refYear"] != year
                or (r["reporterCode"], r["partnerCode"], r["partner2Code"]) != (156, 704, 0)
                or (r["freqCode"], r["flowCode"], r["motCode"], r["customsCode"])
                != ("A", "X", 0, "C00")
                or r["classificationCode"] != "H6"
                or r["aggrLevel"] != 6
            ):
                raise ValueError("Check export dimension")
            seen.add(key)
            if (
                r["qtyUnitCode"] == 5
                and not r["isQtyEstimated"]
                and r["isReported"]
                and r["isOriginalClassification"]
                and not r["isAggregate"]
                and r["qty"] is not None
                and r["qty"] >= 0
                and r["qty"] == int(r["qty"])
            ):
                quantities[key] = int(r["qty"])
    if requested != {(y, k) for k in codes for y in (2024, 2025)}:
        raise ValueError("Requested codes differ from annual selection")
    return quantities


def bounds(lines, supply):
    """Same item units. Allocate one upstream pool across the selected US lines only once."""
    gain = sum(x["gain"] for x in lines)
    # To undo half replacement needs strictly more than half the doubled margin.
    costs = sorted(x["margin"] // 2 + 1 for x in lines)
    if supply < 0 or not lines or any(not 0 <= x["margin"] < 2 * x["gain"] for x in lines):
        raise ValueError("Require a pivotal gain and nonnegative upstream count")
    left = supply
    survive = len(costs)
    for n in costs:
        if n > left:
            break
        left -= n
        survive -= 1
    return {"gain": gain, "ceiling": min(gain, supply), "still_half": survive}


def compare(root, rows, tapes):
    pool = defaultdict(list)
    for r in rows:
        g = r["c"][b"5520"] - r["b"][b"5520"]
        if r["unit"] == "NO" and r["shock"] and 0 <= r["margin"] < 2 * g:
            pool[r["code"][:6]].append(dict(gain=g, margin=r["margin"], row=r))
    q = upstream(root, set(pool))
    sizes = [Counter(k.decode()[:6] for k in t.legend) for t in tapes[1:]]
    groups = {}
    for label, single in [("all", False), ("single", True)]:
        tested = {k: v for k, v in pool.items() if not single or all(s[k] == 1 for s in sizes)}
        usable = {k: bounds(v, q[2025, k]) for k, v in tested.items() if (2025, k) in q}
        both = [k for k in usable if (2024, k) in q]
        groups[label] = dict(
            products=len(tested),
            lines=sum(map(len, tested.values())),
            counted=len(usable),
            counted_lines=sum(len(tested[k]) for k in usable),
            both_years=len(both),
            also_rose=sum(q[2025, k] > q[2024, k] for k in both),
            below_half=sum(2 * v["ceiling"] < v["gain"] for v in usable.values()),
            below_all=sum(v["ceiling"] < v["gain"] for v in usable.values()),
            still_half=sum(v["still_half"] for v in usable.values()),
        )
    examples = {}
    for k in ["842123", "852852"]:
        if not all(s[k] == 1 for s in sizes):
            raise ValueError("Changed US split")
        (entry,) = pool[k]
        r = entry["row"]
        examples[k] = dict(
            before=r["b"][b"5520"],
            reference=r["target"],
            other_origins_2025=r["outside"],
            missing_if_no_china=max(0, r["target"] - r["outside"]),
            after=r["c"][b"5520"],
            from_china_before=q[2024, k],
            from_china=q[2025, k],
            us_china_loss=r["loss"],
            outside_growth=(r["margin"] + r["loss"]) // 2,
            **bounds(pool[k], q[2025, k]),
        )
    return {"groups": groups, "examples": examples}
