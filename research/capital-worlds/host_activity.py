"""Supplement public list prices with the statistics displayed on the model comparison pages."""

import argparse
import gzip
import json
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

from host_plan import DIR, digest, population, sha, utc
from host_quotes import CHOSEN, batch, freeze

from data.evidence import read

PILOT = "deepseek/deepseek-v4.1-flash-20261214"
NOTE = DIR / "workload-plan.md"
CODE = DIR / "host_activity.py"
PRED = DIR / "workload-lock.json"


def address(ident):
    if not re.fullmatch(r"[a-z0-9-]+/[\w.-]+", ident):
        raise ValueError("Unexpected model name")
    return f"https://openrouter.ai/{ident}#providers"


def collect(root, label):
    if freeze(root) != read(CHOSEN):
        raise ValueError("Review earlier lock")
    if label == "b" and (
        utc() - read(root / "pages-a.json")["end"] < 1800 or forecasts(root) != read(PRED)
    ):
        raise ValueError("A fresh second observation and a sealed first choice are required")
    log = root / f"pages-{label}.json"
    if log.exists():
        raise FileExistsError(log)
    partial = log.with_suffix(".partial")
    note = read(partial) if partial.exists() else {"start": utc(), "plan": sha(NOTE), "files": {}}
    if note["plan"] != sha(NOTE):
        raise ValueError("Changed plan")
    for i, (_, _, _, ident, _) in enumerate(population(read(root / "models.json"))):
        name = f"board-{label}-{i:03}.html.gz"
        if name in note["files"]:
            continue
        path = root / name
        if path.exists():
            raise FileExistsError(name)
        url = address(ident)
        start = utc()
        obs = subprocess.run(
            ["curl", "--compressed", "--max-time", "30", "-sS", "-w", "\n%{http_code}", url],
            capture_output=True,
        )
        raw, _, code = obs.stdout.rpartition(b"\n")
        if code in (b"403", b"429", b"401"):
            raise ValueError("Check public availability")
        h = None
        if not obs.returncode and code == b"200" and b"endpointStats" in raw:
            path.write_bytes(gzip.compress(raw, compresslevel=4, mtime=0))
            h = sha(path)
        note["files"][name] = {
            "start": start,
            "end": utc(),
            "status": int(code or b"0"),
            "sha256": h,
        }
        partial.write_text(json.dumps(note, indent=2) + "\n")
        if i % 10 == 0:
            print(i, code, len(raw), flush=True)
        time.sleep(0.65)
    note["end"] = utc()
    log.write_text(json.dumps(note, indent=2) + "\n")
    print(sum(bool(t["sha256"]) for t in note["files"].values()), "pages")


@dataclass(frozen=True)
class Traffic:
    requests: int | None
    speed: Q | None
    duration: int | None
    region: str
    declared: str
    total: int | None


def public_table(html, slug):
    """Read just the structured table backing the public provider display. No scripts executed."""
    parts = (
        json.loads(m[1])[1]
        for m in re.finditer(r"self\.__next_f\.push\((\[1,.*?\])\)</script>", html)
    )
    source = "".join(parts)
    decoder = json.JSONDecoder()
    out = []
    for m in re.finditer(r'\{"dehydratedAt":', source):
        query = decoder.raw_decode(source, m.start())[0]
        key = query.get("queryKey", [])
        if (
            key[:2] == ["model-page", "endpointStats"]
            and key[2].get("permaslug") == slug
            and key[2]["variant"] == "standard"
        ):
            state = query["state"]
            if state["status"] == "success":
                out.append((state["dataUpdatedAt"], state["data"]))
    if len(out) != 1:
        return None, []
    return out[0]


def measures(data, slug):
    table = {}
    seen = set()
    for row in data:
        if row["model_variant_permaslug"] != slug or row["variant"] != "standard":
            raise ValueError("Version or variant differs")
        key = row["provider_name"], row["provider_slug"]
        if key in table or row["id"] in seen:
            raise ValueError("Repeated vendor tag or endpoint")
        seen.add(row["id"])
        s = row.get("stats") or {}
        if s and s["endpoint_id"] != row["id"]:
            raise ValueError("Statistic refers to another endpoint")
        n = s.get("request_count")
        if n is not None and (type(n) is not int or n < 0):
            raise ValueError("Invalid count")
        speed = s.get("p50_throughput")
        table[key] = Traffic(
            n if s.get("window_minutes") == 30 else None,
            Q(str(speed))
            if s.get("throughput_window_minutes") == 30 and speed is not None
            else None,
            s.get("window_minutes"),
            row.get("provider_region") or "",
            row.get("declared_region") or "",
            n,
        )
    return table


def load_pages(root, label, items):
    file = read(root / f"pages-{label}.json")
    if file["plan"] != sha(NOTE) or len(items) != len(file["files"]):
        raise ValueError("Page protocol or scope changed")
    tables = {}
    summary = Counter()
    dates = []
    for i, item in enumerate(items):
        name = f"board-{label}-{i:03}.html.gz"
        event = file["files"][name]
        d, data = None, []
        if event["sha256"]:
            path = root / name
            if sha(path) != event["sha256"]:
                raise ValueError("Changed input")
            d, data = public_table(gzip.decompress(path.read_bytes()).decode(), item.slug)
        summary["pages"] += int(d is not None)
        table = measures(data, item.slug)
        if d is not None:
            dates.append(d)
            summary["near"] += int(abs(d - event["start"] * 1000) <= 120000)
        quotes = {r.key for r in item.quotes}
        cheap = {r.key for r in item.eligible()}
        for key, v in table.items():
            summary["rows"] += 1
            summary["siteField"] += int(bool(v.region))
            summary["declaredField"] += int(bool(v.declared))
            summary["counts"] += int(v.requests is not None)
            summary["otherWindow"] += int(v.duration not in (None, 30))
            summary["speed"] += int(v.speed is not None)
            summary["measured"] += v.requests or 0
            for group, keys in (("ordinary", quotes), ("within", cheap)):
                if key in keys:
                    summary[group + "Linked"] += 1
                    summary[group + "Speed"] += int(v.speed is not None)
                    summary[group + "Counts"] += int(v.requests is not None)
                    summary[group + "Requests"] += v.requests or 0
        summary["ordinary"] += len(quotes)
        summary["within"] += len(cheap)
        tables[item.slug] = (d, table)
    if not dates:
        raise ValueError("No public statistics")
    return tables, {
        **summary,
        "first": min(dates),
        "last": max(dates),
        "start": file["start"],
        "end": file["end"],
    }


def forecasts(root):
    first, _ = batch(root, "a")
    tables, _ = load_pages(root, "a", first)
    rows = []
    for item in first:
        if item.slug == PILOT:
            continue
        table = tables[item.slug][1]
        inputs = []
        for o in sorted(item.eligible(), key=lambda x: x.key):
            a = table.get(o.key)
            if a and a.requests is not None:
                inputs.append(
                    [o.key, str(o.price), a.requests, None if a.speed is None else str(a.speed)]
                )
        rows.append([item.slug, inputs])
    return {
        "plan": sha(NOTE),
        "model": sha(CODE),
        "prior": sha(CHOSEN),
        "pages": sha(root / "pages-a.json"),
        "rules": ["uniform", "cheapest ties", "request count", "median speed"],
        "tests": ["prior < uniform", "uniform < cheapest", "prior < speed"],
        "versions": len(rows),
        "offers": sum(len(r[1]) for r in rows),
        "forecast": digest(rows),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--fetch", choices=("a", "b"))
    opt = p.parse_args()
    d = opt.root / "open-capital/work"
    if opt.fetch:
        collect(d, opt.fetch)
    else:
        print(json.dumps(forecasts(d), indent=2))
