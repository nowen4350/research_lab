"""Define vendor scopes, freeze dated public predictions, collect listing metadata on demand."""

import argparse
import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from data.evidence import read

DIR = Path(__file__).resolve().parent
PLAN = DIR / "hosts-plan.md"
SCRIPT = DIR / "host_plan.py"
LOCK = DIR / "hosts-lock.json"
GROUPS = {
    "C": ("qwen", "deepseek", "moonshotai", "z-ai", "tencent", "minimax"),
    "U": ("openai", "google", "meta", "meta-llama", "nvidia"),
}
TESTS = [
    ["C", "US", "uncapped", ">", 1, 2],
    ["U", "CN+SG", "uncapped", "<", 1, 2],
    ["C", "outsideCN", "affordable", ">=", 9, 10],
    ["C", "gap", "affordable", ">=", 1, 10],
    ["C", "outsideUS", "affordable", ">", "outsideCN+SG"],
    ["C", "verifiedPair", "affordable", "<", 1, 2],
]


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(rows):
    return hashlib.sha256(
        (json.dumps(rows, sort_keys=True, separators=(",", ":")) + "\n").encode()
    ).hexdigest()


def population(directory):
    out = []
    for m in directory["data"]:
        slug = m["canonical_slug"]
        source = m["id"].split("/")[0]
        group = next((key for key, authors in GROUPS.items() if source in authors), None)
        if not group or ":" in m["id"] or not m["is_open_weight"]:
            continue
        if (
            m["architecture"]["output_modalities"] != ["text"]
            or "text" not in m["architecture"]["input_modalities"]
        ):
            continue
        if min(float(m["pricing"][key]) for key in ("prompt", "completion")) <= 0:
            continue
        link = m["links"]["details"]
        if (
            not re.fullmatch(r"[a-z0-9-]+/[\w.-]+", slug)
            or link != f"/api/v1/models/{slug}/endpoints"
        ):
            raise ValueError(f"Review link {link}")
        out.append([slug, group, source, m["id"], "https://openrouter.ai" + link])
    if len({line[0] for line in out}) != len(out):
        raise ValueError("Duplicate model version")
    return sorted(out)


def seal(root):
    rows = population(read(root / "models.json"))
    providers = read(root / "allproviders.json")["data"]
    counts = {key: sum(k == key for s, k, *rest in rows) for key in GROUPS}
    if counts != {"C": 66, "U": 23} or len({r["name"] for r in providers}) != len(providers):
        raise ValueError("Review source universe")
    return {
        "plan": sha(PLAN),
        "code": sha(SCRIPT),
        "population": digest(rows),
        "counts": counts,
        "sources": {n: sha(root / n) for n in ("models.json", "allproviders.json")},
        "providers": len(providers),
        "calls": TESTS,
        "predictions": digest([rows, TESTS]),
        "timedCalls": ["recent>cheap", "pair>=cheap+2", "cross>=pair"],
    }


def utc():
    return int(datetime.now(UTC).timestamp())


def get(url, path):
    """One unauthenticated public request. Record only whitelisted caching fields."""
    if path.exists():
        raise FileExistsError(path)
    start = utc()
    p = subprocess.run(
        [
            "curl",
            "-sS",
            "--max-time",
            "20",
            "--connect-timeout",
            "6",
            "-D",
            "-",
            "--output",
            str(path.with_suffix(".part")),
            url,
        ],
        capture_output=True,
        text=True,
    )
    h = dict((a.lower(), b.strip()) for a, b in re.findall(r"^([\w-]+):([^\n]*)", p.stdout, re.M))
    status = re.findall(r"^HTTP/\S+ (\d+)", p.stdout, re.M)
    temp = path.with_suffix(".part")
    code = int(status[-1]) if status else 0
    date = parsedate_to_datetime(h["date"]).timestamp() if "date" in h else None
    tag = None
    if not p.returncode and code == 200 and temp.is_file():
        try:
            contents = read(temp)
        except (ValueError, UnicodeError):
            contents = {}
        if isinstance(contents.get("data", {}).get("endpoints"), list):
            temp.rename(path)
            tag = sha(path)
    return {
        "start": start,
        "end": utc(),
        "status": code,
        "exit": p.returncode,
        "date": date,
        "age": h.get("age"),
        "sha256": tag,
    }


def collect(root, label):
    lock = read(LOCK)
    if seal(root) != lock:
        raise ValueError("Population changed")
    rows = population(read(root / "models.json"))
    if label == "b":
        route = read(DIR / "host-choice.json")
        first = root / "sample-a.json"
        if sha(first) != route["first"] or utc() - read(first)["end"] < 1800:
            raise ValueError("Need an earlier frozen route choice and distinct time window")
    log = root / f"sample-{label}.json"
    if log.exists():
        raise FileExistsError(log)
    stats = {"start": utc(), "population": lock["population"], "responses": {}}
    partial = log.with_suffix(".partial")
    if partial.is_file():
        stats = read(partial)
        if stats["population"] != lock["population"]:
            raise ValueError("Inconsistent partial response file")
    records = stats["responses"]
    for _attempt in range(2):
        for i, (*_, url) in enumerate(rows):
            name = f"offers-{label}-{i:03}.json"
            tries = records.setdefault(name, [])
            if (
                len(tries) >= 2
                or tries
                and (tries[-1]["sha256"] or tries[-1]["status"] in (401, 403, 404))
            ):
                continue
            obs = get(url, root / name)
            tries.append(obs)
            partial.write_text(json.dumps(stats, indent=2) + "\n")
            if obs["status"] in (401, 403, 429):
                raise ValueError("Request declined or throttled. Review public access.")
            if i % 10 == 0:
                print(i, obs["status"], flush=True)
            # Pace the finite public download.
            time.sleep(0.55)
    stats["end"] = utc()
    log.write_text(json.dumps(stats, indent=2) + "\n")
    print(sum(bool(t[-1]["sha256"]) for t in records.values()), "responses")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--fetch", choices=("a", "b"))
    a = p.parse_args()
    root = a.root / "open-capital/work"
    if a.fetch:
        collect(root, a.fetch)
    else:
        print(json.dumps(seal(root), indent=2))
