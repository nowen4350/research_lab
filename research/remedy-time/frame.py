"""Freeze a paired US recall test from the frame alone. No completion reports used."""

import hashlib
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
REMOTE = re.compile(r"over[ -]the[ -]air|\bOTA\b", re.I)
# Manual route classification from field 22. The exact summaries are hashed.
ROUTES = {
    "ota": "23V708 24V497 24V623 24V718 24V827 24V865 25V585",
    "choice": "22V825 23V165 23V801 24V757 25V235",
    "hardware": "22V411 22V928 23V418 24V456 24V457 24V466 24V499 24V962 25V085 25V387",
    "hybrid": "24V011",
    "superseded": "25V065",
}
TAG = {key: tag for tag, s in ROUTES.items() for key in s.split()}
DAYS = (90, 180, 365)


def require(ok, description):
    if not ok:
        raise ValueError(description)


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(v):
    return (
        json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    ).encode()


def source_files(root):
    files = read(HERE / "frame-files.json")["files"]
    require(set(files) == {"RCL.txt", "rule.html", "FLAT_RCL_POST_2010.zip"}, "source register")
    for k, v in files.items():
        raw = (root / k).read_bytes()
        require(len(raw) == v["bytes"] and digest(raw) == v["sha256"], k)
    schema = (root / "RCL.txt").read_text()
    for number, field in [
        (2, "CAMPNO"),
        (8, "MFGNAME"),
        (12, "POTAFF"),
        (13, "ODATE"),
        (16, "RCDATE"),
        (22, "CORRECTIVE_ACTION"),
    ]:
        require(re.search(rf"^{number}\s+{field}\b", schema, re.M), field)
    text = (root / "rule.html").read_text()
    require(
        "six consecutive quarters" in text
        and "inspected and determined not to need repair" in text,
        "reporting rule",
    )


def iso(value):
    return date.fromisoformat(value).isoformat() if value else None


def campaign(k, rows):
    row = rows[0]
    return dict(
        make_model_year=sorted({tuple(r[2:5]) for r in rows}),
        manufacturer=row[7],
        population=int(row[11] or "0"),
        received=iso(row[15]),
        notice=row[12],
        ota=bool(REMOTE.search(row[21])),
        action_sha256=digest(row[21].encode("latin1")),
        code=k,
    )


def match(a, b):
    if a["manufacturer"] != b["manufacturer"]:
        return False
    if a["make_model_year"] != b["make_model_year"]:
        return False
    x, y = a["population"], b["population"]
    if min(x, y) < 1000 or max(x, y) > 4 * min(x, y):
        return False
    gap = abs((date.fromisoformat(a["received"]) - date.fromisoformat(b["received"])).days)
    return gap <= 182


def pairs(data):
    pos = [v for v in data.values() if v["ota"]]
    alt = [v for v in data.values() if not v["ota"]]
    return sorted((a["code"], b["code"]) for a, b in product(pos, alt) if match(a, b))


def screen(root):
    source_files(root)
    groups = defaultdict(list)
    n = 0
    with (
        zipfile.ZipFile(root / "FLAT_RCL_POST_2010.zip") as z,
        z.open("FLAT_RCL_POST_2010.txt") as f,
    ):
        for line in f:
            n += 1
            row = line.rstrip(b"\r\n").decode("latin1").split("\t")
            require(len(row) == 29, "recall row width")
            if row[10] == "V" and "20200101" <= row[15] < "20260101":
                groups[row[1]].append(row)
    # Count a campaign once regardless of repeated component and model rows.
    require(all(re.fullmatch(r"\d\dV[0-9A-Z]{3}000", k) for k in groups), "campaign suffix")
    campaigns = {}
    for name, rows in groups.items():
        k = name[:6]
        item = campaign(k, rows)
        if any(len({r[i] for r in rows}) != 1 for i in [7, 11, 12, 15, 21]):
            raise ValueError(f"conflicting campaign fields {k}")
        campaigns[k] = item
    selected = pairs(campaigns)
    keys = {v for pair in selected for v in pair}
    require(keys == set(TAG), "manual route register")
    counts = Counter("ota" if d["ota"] else "other" for d in campaigns.values())
    sample = {}
    for k in sorted(keys):
        d = campaigns[k]
        d["make_model_year"] = [list(t) for t in d["make_model_year"]]
        d["notice"] = iso(d["notice"])
        d["route"] = TAG[k]
        sample[k] = d
    return dict(rows=n, vehicle_campaigns=len(groups), mentions=dict(counts), campaigns=sample)


def classify(a, b):
    if b["route"] != "hardware":
        return "ineligible"
    if a["notice"] < a["received"]:
        return "before"
    if a["route"] == "choice":
        return "choice"
    if a["route"] == "ota":
        return "primary"
    raise ValueError("unexpected remedy")


def predictions(summary):
    data = summary["campaigns"]
    require(set(data) == set(TAG), "incomplete sample")
    for k, r in data.items():
        require(
            r["route"] == TAG[k]
            and r["code"] == k
            and r["ota"] == (r["route"] in {"ota", "choice"}),
            "route",
        )
        require(r["population"] >= 1000 and r["notice"] and r["make_model_year"], "criteria")
        require(len(r["action_sha256"]) == 64, "summary digest")
    return [
        dict(left=left, right=right, group=classify(data[left], data[right]), lead_pp=10)
        for left, right in pairs(data)
    ]


def freeze(summary):
    pred = predictions(summary)
    counts = Counter(p["group"] for p in pred)
    require(counts == dict(primary=6, before=2, choice=4, ineligible=3), "group counts")
    return dict(
        frame_sha256=digest(canonical(summary)),
        pairs_sha256=digest(canonical(pred)),
        days=list(DAYS),
        primary_day=180,
        minimum_lead=str(Fraction(1, 10)),
        counts=dict(counts),
        pairs=pred,
    )


def load():
    summary = read(HERE / "frame.json")
    locked = read(HERE / "pairs-lock.json")
    require(freeze(summary) == locked, "frozen pairs")
    return summary, locked


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    data, lock = load()
    print(len(data["campaigns"]), "campaigns", lock["counts"])
    if args.check:
        require(screen(args.check) == data, "frame differs")
        print(data["rows"], "input rows")
