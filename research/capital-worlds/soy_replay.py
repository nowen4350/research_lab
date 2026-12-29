"""Audit eight soybean summaries or rebuild all eight from the named private inputs."""

import argparse
import hashlib
import json
from importlib import import_module
from pathlib import Path

from soy_inputs import FOLDER, HERE, compare, manifest, render, sha, verify
from soy_routes import require

SOURCES = {
    "annual": 37,
    "arrival": 72,
    "balance": 31,
    "buyers": 20,
    "customs": 48,
    "receivers": 14,
    "shipping": 12,
}
GROUPS = (*SOURCES, "transit")
DIGEST = "7851ff44e2edbfd5eef5948488e5a062e4c88df43c13f19843db794d9e7df4f8"


def public(folder=HERE):
    """Check exact ledgers, result bytes and a few cross-file identities."""
    files = [folder / f"soy-{k}-inputs.json" for k in SOURCES]
    files.extend(folder / f"soy-{k}.json" for k in GROUPS)
    listing = "".join(f"{p.name} {sha(p)}\n" for p in sorted(files))
    require(hashlib.sha256(listing.encode()).hexdigest() == DIGEST, "Public bytes changed")
    v = {}
    for k in GROUPS:
        raw = (folder / f"soy-{k}.json").read_bytes()
        v[k] = json.loads(raw)
        require(render(v[k]) == raw, "Noncanonical result")
    for y in ("2018", "2025"):
        row = v["annual"]["episodes"][y]["receipts"]
        require(abs(row["total"] - row["outside"] - row["us"]) <= 1, "Import arithmetic")
    national = v["customs"]["Brazil_four_legs_block_months"]["12"]
    require(v["receivers"]["before_import_checks"] == national, "Changes in matched markets")
    r = v["arrival"]["October_start"]
    for k, (a, b) in v["balance"]["China"]["with_receipts"].items():
        book = {"PSD": "CH2025", "CASDE": "CASDE25", "Post": "Post"}[k]
        changes = [
            r[str(y) + "_levels"]["total"] + p - use - exports
            for y, (p, _, use, _, exports, _, _) in enumerate(v["balance"]["books"][book], 2024)
        ]
        require(changes == [a, b], "Observed import balances")
        require(b == v["balance"]["China"]["no_growth_residual"][k][0][0], "Stock stress base")
        require(
            b - v["balance"]["China"]["no_growth_residual"][k][0][2] == r["change"]["outside"],
            "Removed outside growth",
        )
    return v


def documents():
    docs = {}
    for k, n in SOURCES.items():
        entries = manifest(k)
        require(len(entries) == n and docs.keys().isdisjoint(entries), "Manifest size or overlap")
        docs.update(entries)
    require(
        len({m["sha256"] for m in docs.values()}) == len(docs) == 234
        and sum(m["bytes"] for m in docs.values()) == 54757686,
        "Source identity",
    )
    return docs


def run(root=None):
    public()
    docs = documents()
    print(f"Public checks passed for {len(GROUPS)} results and {len(docs)} source descriptions.")
    if root is None:
        print("No source data read. Supply --root for the complete offline rebuild.")
        return
    folder = (Path(root) / FOLDER / "inputs").resolve(strict=True)
    verify(folder, docs)
    print(f"Verified {len(docs)} files, {sum(v['bytes'] for v in docs.values())} bytes.")
    data = {}
    for k in GROUPS:
        compute = import_module("soy_" + k).compute
        if k == "balance":
            data[k] = compute(folder, data["arrival"]["October_start"])
        else:
            data[k] = compute(folder)
        compare(k, data[k])
    print(f"{len(data)} byte-exact rebuilds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help=f"Private directory containing {FOLDER}/inputs")
    run(parser.parse_args().root)
