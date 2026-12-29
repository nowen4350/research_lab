"""Rank subsequently granted exclusions. These records omit rejected requests."""

import hashlib
import re
from collections import Counter, defaultdict

from pypdf import PdfReader
from tariff_game_lock import HERE
from tariff_inputs import TRAIN, china

from data.evidence import anchors, archived, read

LINES = {
    "first-sep-1": 12,
    "first-sep-2": 4,
    "first-dec-1": 6,
    "second-feb-1": 55,
    "second-feb-2": 10,
    "second-may-1": 79,
}


def parse(text, n):
    rows = re.findall(r"(?im)^\s*(\d+)\s+(?:(ex)\s+)?(\d{8})(?!\d)", text)
    if [int(i) for i, _, _ in rows] != list(range(1, n + 1)) or not n:
        raise ValueError("Nonconsecutive exclusion rows")
    return [(code, bool(partial)) for _, partial, code in rows]


def evidence(root, awards):
    grants = defaultdict(list)
    for key, record in read(HERE / "bargaining-awards.json")["documents"].items():
        path = archived(awards, key, record)
        if record["format"] == "html":
            anchors(path, record, compact=True)
            continue
        raw = "\n".join(page.extract_text() for page in PdfReader(path).pages)
        grants[key.split("-")[0]].extend(parse(raw, LINES[key]))
    if sum(map(len, grants.values())) != sum(LINES.values()):
        raise ValueError("Missing exclusion records")
    history = defaultdict(set)
    original = read(HERE / "target-inputs.json")["documents"]
    for name, n in TRAIN.items():
        file = root / "tariff-test/v1" / (name + ".pdf")
        if hashlib.sha256(file.read_bytes()).hexdigest() != original[file.name]["sha256"]:
            raise ValueError("Changed earlier list")
        batch = "first" if name in ("jul", "aug") else "second"
        history[batch].update(china(file, n))
    return grants, history


def ranks(rows, active, positive, scores, *, matched):
    """Pool positive-negative pairs. Also give one vote to each chapter."""
    strata = defaultdict(lambda: ([], []))
    for i in active:
        key = (rows[i]["hs"][:2], tuple(map(bool, rows[i]["history"]))) if matched else ("", ())
        strata[key][int(i in positive)].append(i)
    points = defaultdict(Counter)
    counts = Counter()
    products = compared = 0
    for (h, _), (no, yes) in strata.items():
        if not yes or not no:
            continue
        products += len(yes) + len(no)
        compared += len(yes)
        counts[h] += len(yes) * len(no)
        for name, score in scores.items():
            points[h][name] += sum(
                (score[a] > score[b]) + 0.5 * (score[a] == score[b]) for a in yes for b in no
            )
    n = sum(counts.values())
    result = {"pairs": n, "products": products, "compared_grants": compared}
    if not n:
        return result
    totals = {k: sum(row[k] for row in points.values()) for k in scores}
    result["pooled"] = {k: v / n for k, v in totals.items()}
    result["inverse_pt"] = 1 - result["pooled"]["pt"]
    if matched:
        result["chapters"] = len(counts)
        result["equal"] = {
            k: sum(points[h][k] / c for h, c in counts.items()) / len(counts) for k in scores
        }
        if len(counts) > 1:
            result["omit_advantage"] = {}
            for rival in ("p", "value"):
                differences = [
                    (totals["pt"] - totals[rival] - points[h]["pt"] + points[h][rival]) / (n - c)
                    for h, c in counts.items()
                ]
                result["omit_advantage"][rival] = [min(differences), max(differences)]
    return result


def grant_test(root, awards, rows, scores):
    grants, history = evidence(root, awards)
    result = {}
    for name, lines in grants.items():
        active = [
            i for i, r in enumerate(rows) if r["hit"] and bool(r["first"]) == (name == "first")
        ]
        batch = {
            "entries": len(lines),
            "partial": sum(flag for _, flag in lines),
            "subheadings": len({v for v, _ in lines}),
            "groups": len({v[:6] for v, _ in lines}),
            "n": len(active),
        }
        any_line = {v[:6] for v, _ in lines}
        for scope, eligible in (
            ("matched", any_line),
            ("whole", {v[:6] for v, partial in lines if not partial}),
            ("literal", {v[:6] for v, _ in lines if v in history[name]}),
        ):
            positive = {i for i in active if rows[i]["hs"] in eligible}
            batch[scope] = {
                "positive": len(positive),
                **ranks(rows, active, positive, scores, matched=True),
            }
            if scope == "matched":
                batch["positive"] = len(positive)
                batch["all"] = ranks(rows, active, positive, scores, matched=False)
            if scope == "whole":
                # Second convention: remove partial-only groups from the risk set.
                retained = [i for i in active if rows[i]["hs"] not in any_line - eligible]
                batch["drop_partial"] = ranks(rows, retained, positive, scores, matched=True)
        result[name] = batch
    return result
