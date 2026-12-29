"""Read ten sealed inputs on the compute host. Never emit row identities."""

import hashlib
import json
import logging
import tarfile
from collections import Counter

from filing_assignment_check import direct
from filing_download import LIMIT, pilot, public_id
from filing_forms import extract, part
from filing_inputs import HERE, LOCAL, checked, concordance, pages, sha, tariff_lines
from filing_posts import requests
from filing_study import pins
from grant_depth import compare


def observations(root, n, rows, frequency):
    unseen = {public_id(n, p): p for p in rows}
    if len(unseen) != len(rows):
        raise ValueError("Nonunique record")
    inert = [0, 0]
    result = []
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    sources = [f"forms{n}", f"replica{n}"] + (["remainder"] if n == 1 else [])
    digests = pins()
    for name in sources:
        key = LOCAL / f"{name}.tar.xz"
        if sha(root / key) != digests[str(key)]:
            raise ValueError("Document archive changed")
        with tarfile.open(root / key, mode="r|xz") as tf:
            receipts = json.loads(part(tf, "receipts.json", 1_000_000))
            for r in receipts:
                data = None
                if r["status"] == "pdf":
                    data = part(tf, r["id"] + ".pdf", LIMIT)
                    if len(data) != r["bytes"] or hashlib.sha256(data).hexdigest() != r["sha256"]:
                        raise ValueError("Application receipt mismatch")
                # Attempts also include repeat requests, outside this study.
                p = unseen.pop(r["id"], None)
                if p is None:
                    continue
                if p.pair not in frequency:
                    if data is None:
                        inert[p.label] += 1
                    continue
                if data is None:
                    result.append((p, "missing", None))
                else:
                    a = extract(p, data)
                    result.append(
                        (p, a.status, a.outcome("neither") if a.status == "linked" else None)
                    )
            if tf.next() is not None:
                raise ValueError("Unexpected attachment")
    if unseen or len(result) != len(frequency):
        raise ValueError("First filings missing from sealed attempts")
    return result, inert


def rebuild(root):
    actions = tariff_lines({j: pages(root, f"action{j}") for j in (1, 2)})
    schedule = concordance(checked(root, "IMDB1804.ZIP"))
    expected = json.loads((HERE / "filing-pooling.json").read_text())["support"]
    output = {}
    for j in (1, 2):
        first = {}
        for p in sorted(requests(root, j, decisions=True), key=lambda p: (p.day, p.doc)):
            if p.code in schedule and p.code[:8] in actions[j]:
                first.setdefault(p.pair, p)
        example = pilot(root, j)
        rows = [p for p in first.values() if public_id(j, p) != example]
        den, frequency = direct([(p.name, p.code, p.label) for p in rows])
        table = expected[str(j)]["attempts"]
        if (len(rows), len(frequency), den) != (
            table["n"],
            table["mutable"],
            int(table["conditional"]["allocations"]),
        ):
            raise ValueError("Unexpected grant count")
        items, inert = observations(root, j, rows, frequency)
        balances = Counter()
        records = []
        for p, kind, x in items:
            c = den * p.label - frequency[p.pair]
            balances[0, p.name] += c
            balances[1, p.code] += c
            records.append((c, kind, x))
        if any(balances.values()):
            raise ValueError("Per-applicant or per-product grants changed")
        table, weights, pivot = compare(den, len(rows), records, inert)
        if not Counter(pivot + [weights[0]]) <= Counter(weights):
            raise ValueError("Invalid pivot subset")
        output[str(j)] = table
    return output
