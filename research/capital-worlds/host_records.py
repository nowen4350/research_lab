"""Tie the population, dated downloads, display diagnostics and literature to the notes."""

import argparse
import gzip
import json
import logging
from collections import Counter
from dataclasses import replace
from pathlib import Path

from host_activity import address, load_pages, public_table
from host_plan import population, sha
from host_quotes import CAP, DIR, batch, calls, initial, screen

from data.evidence import anchors, read

LEDGER = DIR / "host-evidence.json"
MANIFEST = DIR / "host-snapshots.json"
RESULTS = DIR / "host-records.json"


def downloads(folder):
    fixed = population(read(folder / "models.json"))
    records = {}
    for label in ("a", "b"):
        listings = f"sample-{label}.json"
        pages = f"pages-{label}.json"
        for item in (listings, pages):
            records[item] = {"sha256": sha(folder / item), "format": "collection log"}
        listing = read(folder / listings)
        public = read(folder / pages)
        for i, (_, _, _, ident, url) in enumerate(fixed):
            x = f"offers-{label}-{i:03}.json"
            y = f"board-{label}-{i:03}.html.gz"
            for name, src, obs in [
                (x, url, listing["responses"][x][-1]),
                (y, address(ident), public["files"][y]),
            ]:
                code = obs["sha256"]
                if not code:
                    continue
                if obs["status"] != 200 or sha(folder / name) != code:
                    raise ValueError(f"Wrong download {name}")
                records[name] = {"url": src, "sha256": code}
    return {
        "date": "2026-12-27 UTC",
        "note": "Stored with gzip mtime zero. URLs may have changed.",
        "documents": records,
    }


def literature(folder):
    docs = read(LEDGER)["documents"]
    n = 0
    for key, record in docs.items():
        file = folder / key
        if sha(file) != record["sha256"]:
            raise ValueError(f"Source changed {key}")
        if key in ("models.json", "allproviders.json"):
            continue
        anchors(file, record, compact=True)
        n += len(record["checks"])
    if not n:
        raise ValueError("Check passages")
    return [len(docs), n]


def where(region):
    if region == "us" or region.startswith(("us-", "eastus")):
        return "us"
    if region == "eu" or region.startswith("eu-"):
        return "eu"
    return "unassigned"


def diagnostic(folder, label, items):
    data = read(folder / f"pages-{label}.json")
    ids = []
    totals = Counter()
    for i, x in enumerate(items):
        key = f"board-{label}-{i:03}.html.gz"
        if not data["files"][key]["sha256"]:
            continue
        page = gzip.decompress((folder / key).read_bytes()).decode()
        _, raw = public_table(page, x.slug)
        for row in raw:
            ids.append(row["id"])
            s = row.get("stats")
            if not s:
                continue
            totals["reports"] += 1
            totals["sameAsLatency"] += int(
                s.get("request_count") is not None
                and s["request_count"] == s.get("latency_request_count")
            )
            totals["both30"] += int(
                s.get("window_minutes") == s.get("throughput_window_minutes") == 30
            )
            totals["speedDay"] += int(s.get("throughput_window_minutes") == 1440)
    return {**totals, "rows": len(ids), "distinct": len(set(ids))}


def activity(items, tables, group, cap):
    matrix = {}
    qty = Counter()
    all_rows = []
    for x in items:
        if x.group != group:
            continue
        accepted = []
        for z in x.eligible(cap):
            row = tables[x.slug][1].get(z.key)
            if not row:
                qty["unlinked"] += 1
                continue
            accepted.append(replace(z, speed=row.speed))
            if row.requests is None:
                qty["missing"] += 1
                continue
            q = row.requests
            qty["observed"] += 1
            qty["zero"] += int(q == 0)
            qty["total"] += q
            hq = (
                z.country
                if z.country in ("US", "CN", "SG")
                else ("other" if z.country else "unknown")
            )
            reg = where(row.region)
            matrix.setdefault(hq, Counter())[reg] += q
            qty["taggedUS"] += q * (reg == "us")
            qty["unassigned"] += q * (reg == "unassigned")
            qty["us"] += q * (hq == "US")
            qty["cn"] += q * (hq == "CN")
            qty["sg"] += q * (hq == "SG")
            qty["noHQ"] += q * (not z.country)
        all_rows.append(replace(x, quotes=tuple(accepted)))
    if sum(sum(v.values()) for v in matrix.values()) != qty["total"]:
        raise ValueError("Site proxy totals differ")
    return {"requests": dict(qty), "byHeadquarters": matrix, "joinedSpeed": screen(all_rows, None)}


def summary(folder):
    a = initial(folder)
    by_date = {}
    for label in ("a", "b"):
        items, _ = batch(folder, label)
        pages, stats = load_pages(folder, label, items)
        by_date[label] = {
            "stats": stats,
            "status": diagnostic(folder, label, items),
            "classes": {
                g: {
                    name: activity(items, pages, g, k)
                    for name, k in (("limited", CAP), ("ordinary", None))
                }
                for g in ("C", "U")
            },
        }
    missing = {}
    for g in ("C", "U"):
        table = a["byBasket"][g]["5/4"]
        n = table["versions"] - table["reported"]
        missing[g] = {
            key: [table[key], table[key] + n] for key in ("outsideCN", "outsideCS", "outsideUS")
        }
    return {"first": a, "bounds": missing, "public": by_date, "sources": literature(folder)}


def check(data):
    a = data["first"]
    if a["calls"] != calls(a["byBasket"]) or sum(a["calls"]) != a["nominalPasses"]:
        raise ValueError("Recheck first six calls")
    records = read(LEDGER)["documents"]
    if data["sources"] != [len(records), sum(len(v.get("checks", [])) for v in records.values())]:
        raise ValueError("Passages changed")
    for z in data["public"].values():
        for sample, key in (("limited", "withinRequests"), ("ordinary", "ordinaryRequests")):
            if (
                sum(z["classes"][g][sample]["requests"]["total"] for g in ("C", "U"))
                != z["stats"][key]
            ):
                raise ValueError("Counter coverage changed")
    return data["sources"] + [len(read(MANIFEST)["documents"])]


def run():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    p = argparse.ArgumentParser(description=__doc__)
    choices = p.add_mutually_exclusive_group(required=True)
    choices.add_argument("--build", type=Path)
    choices.add_argument("--root", type=Path)
    choices.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.root or a.build:
        folder = (a.root or a.build) / "open-capital/work"
        files = downloads(folder)
        data = summary(folder)
        if a.build:
            for path, obj in ((MANIFEST, files), (RESULTS, data)):
                path.write_text(json.dumps(obj, indent=2) + "\n")
        elif files != read(MANIFEST) or data != read(RESULTS):
            raise ValueError("Review snapshot or summary changes")
    else:
        data = read(RESULTS)
    print("References, passages, private window files", check(data))


if __name__ == "__main__":
    run()
