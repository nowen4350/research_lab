"""Pins and ordered, offline replay of all four sealed prediction exercises."""

import json
import re
from pathlib import Path

from objection_archive import private
from objection_inputs import CORE, HERE, PREFIX, filename, project, sha, write_json

# Protocol then probability digest. Keep the historical locks, including failed tests.
LOCKS = {
    "": "25d23e40d25ee79613c80418ae024106e449054e6296316accf4c7394a43bf69",
    "reversal-": "1536eaa36d821f0ff0e7a6cf1290eab7108a4b32742a12b66dc36b51480fc05f",
    "route-": "f4a49b5ace225e46db8c5ab909050aa9c78209c5fe2d8ef4972095696146c35a",
    "renewal-": "c0404d549f5b200b3b1d0836b5ecf0332a54999695ae645d99a015bf71640ec1",
}
SOURCES = HERE / "objection-inputs.json"
TAPES = {
    f"reallocation/v1/IMDB{s}.ZIP"
    for s in (1804, 1807, 1812, 1904, 1907, 1912, 2004, 2007, 2012, 2104, 2107, 2112)
}


def index():
    return json.loads(SOURCES.read_text())["documents"]


def pins():
    from objection_cargo import FILL, MONTHS, key

    docs = index()
    entries = {k: v["sha256"] for k, v in docs.items()}
    if (
        len(entries) != 91
        or not {key(t) for t in MONTHS if t != FILL} <= entries.keys()
        or key(FILL) in entries
        or len(set(entries.values())) != len(entries)
        or {k for k in entries if Path(k).parent != PREFIX} != TAPES
        or any(entries[str(PREFIX / k)] != v for k, v in CORE.items())
        or any(not re.fullmatch("[a-f0-9]{64}", v) for v in entries.values())
        or any(v["bytes"] <= 0 or not v["url"] for v in docs.values())
    ):
        raise ValueError("Bad input index")
    return entries


def verify_inputs(root):
    docs = index()
    for key, expected in pins().items():
        p = root / key
        if p.stat().st_size != docs[key]["bytes"] or sha(p) != expected:
            raise ValueError(f"Archive mismatch for {key}")
    print("Verified", len(docs), "pinned sources", flush=True)


def artifact(name):
    return HERE / f"objection-{name}.json"


def check_locks():
    from objection_extension import spec
    from objection_lock import signatures

    counts = {}
    for arm, expected in LOCKS.items():
        lock = artifact(arm + "predictions")
        value = json.loads(lock.read_text())
        scores = json.loads(artifact(arm + "scores").read_text())
        if expected != sha(lock) or expected != scores["lock_sha256"]:
            raise ValueError(f"Wrong prediction lock or score reference: {lock.name}")
        if any(sha(HERE / k) != h for k, h in value["code_sha256"].items()):
            raise ValueError(f"Forecast definition changed: {arm}")
        if arm in {"", "reversal-"}:
            recipe = signatures() if not arm else spec()
            if any(value[k] != v for k, v in recipe.items()):
                raise ValueError("Mismatched specification")
            sizes = (
                {k: value[k]["future"] for k in ("old", "current", "portal")}
                if not arm
                else {k: value["sizes"][k] for k in ("Q2", "Q3")}
            )
            n = 0
            for k, size in sizes.items():
                hashes = value["probabilities"][k] if arm else value[k]["held"]
                if set(hashes) != set(recipe["models"]):
                    raise ValueError("Incomplete prediction set")
                n += size * len(hashes) * len(recipe["sellers"])
        else:
            if value["source"] != CORE["new.zip"]:
                raise ValueError("Different portal source")
            n = sum(value["held"].values()) * len(value["predictions"])
        counts[arm.rstrip("-") or "entry"] = n
    if tuple(counts.values()) != (987984, 2823360, 37056, 117840):
        raise ValueError("Held coverage changed")
    return counts


def exact(work, reference):
    target = work / reference.name
    if target.read_bytes() != reference.read_bytes():
        raise ValueError(f"Replay mismatch: {reference.name}")
    print("Exact", target.name, sha(target), flush=True)


def forecast(root, work):
    """Recreate predictions and score only after reproducing the respective lock."""
    import objection_contrast
    import objection_decision
    import objection_extension
    import objection_follow
    import objection_lock
    import objection_renewal
    import objection_route
    import objection_score

    def project_all(reveal):
        for which in ("portal", "requests", "links"):
            project(root, filename(work, which, reveal), which, reveal=reveal)

    work = private(work)
    project_all(False)
    write_json(work / objection_lock.LOCK.name, objection_lock.create(root, work))
    exact(work, objection_lock.LOCK)
    project_all(True)
    write_json(work / objection_score.RESULT.name, objection_score.run(root, work))
    exact(work, objection_score.RESULT)
    for predictor, scorer in (
        (objection_extension, objection_contrast),
        (objection_route, objection_decision),
        (objection_renewal, objection_follow),
    ):
        predictor.create(root, work)
        exact(work, predictor.LOCK)
        values = scorer.run(root, work)
        if scorer is objection_contrast:
            write_json(work / scorer.RESULT.name, values)
        exact(work, scorer.RESULT)
