"""Score allocation of unopened answers conditional on observed disposition margins."""

import json
import logging
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

from filing_download import ENDPOINT, pilot
from filing_forms import decode_archive, part
from filing_inputs import HERE, LOCAL, sha
from filing_lock import require
from filing_replication import LOCK, assignment, frame, lock

RECEIPTS = HERE / "filing-replica-archives.json"


def sources():
    docs = json.loads(RECEIPTS.read_text())["documents"]
    if set(docs) != {"replica1.tar.xz", "replica2.tar.xz"} or any(
        x["endpoint"] != ENDPOINT for x in docs.values()
    ):
        raise ValueError("Invalid replication sources")
    return docs


def replica_pins():
    return {str(LOCAL / name): info["sha256"] for name, info in sources().items()}


def group_gain(n, g, m, h):
    return assignment(n, g, m, h) - assignment(n, g, m, h, odds=1)


def completion_bounds(group, usable):
    """Assign every missing answer adversely or favorably, keeping decisions fixed."""
    n = len(group)
    g = sum(r.post.label for r in group)
    seen = [(usable[r.post.doc], r.post.label) for r in group if r.post.doc in usable]
    h = sum(x * y for x, y in seen)
    m = sum(x for x, _ in seen)
    open_yes = g - sum(y for _, y in seen)
    open_no = n - len(seen) - open_yes
    alternatives = [
        group_gain(n, g, m + i + j, h + i) for i in range(open_yes + 1) for j in range(open_no + 1)
    ]
    return min(alternatives), max(alternatives)


def evaluate_groups(groups):
    """Each block contains (answer, decision) pairs and the four-digit stratum."""
    from filing_selection import exact_odds

    null = game = denominator = cases = 0
    excluded = defaultdict(lambda: [0.0, 0])
    for heading, pairs in groups:
        n = len(pairs)
        g = sum(y for _, y in pairs)
        m = sum(x for x, _ in pairs)
        h = sum(x * y for x, y in pairs)
        if 0 < g < n and 0 < m < n:
            log_null = assignment(n, g, m, h, odds=1)
            log_alt = assignment(n, g, m, h)
            null -= log_null
            game -= log_alt
            denominator += n
            cases += 1
            excluded[heading][0] += log_alt - log_null
            excluded[heading][1] += n
    by_heading = [
        (null - game - adv) / (denominator - n) for adv, n in excluded.values() if n < denominator
    ]
    association = exact_odds([pairs for _, pairs in groups])
    if association["n"] != denominator or association["groups"] != cases:
        raise ValueError("Margin mismatch")
    return {
        "informative": cases,
        "n": denominator,
        "headings": len(excluded),
        "loss_uniform": null / denominator if denominator else None,
        "loss_tripled": game / denominator if denominator else None,
        "gain": (null - game) / denominator if denominator else None,
        "leave_heading": [min(by_heading), max(by_heading)] if by_heading else None,
        "association": association,
        "passes": bool(
            cases >= 10 and null - game >= 0.01 * denominator and by_heading and min(by_heading) > 0
        ),
    }


def different_names(frame, usable):
    blocks = []
    n = 0
    lower = upper = 0.0
    for group in frame.code:
        pairs = [(usable[r.post.doc], r.post.label) for r in group if r.post.doc in usable]
        blocks.append((group[0].post.code[:4], pairs))
        n += len(group)
        lo, hi = completion_bounds(group, usable)
        lower += lo
        upper += hi
    return {
        "frame": n,
        "codes": len(blocks),
        "readable": sum(len(pairs) for _, pairs in blocks),
        "score": evaluate_groups(blocks),
        "all_row_bounds": [lower / n, upper / n],
    }


def paired_names(frame, usable):
    pairs = []
    for denial, approval in frame.same:
        low = next((r for r in denial if r.post.doc in usable), None)
        high = next((r for r in approval if r.post.doc in usable), None)
        if low is None or high is None:
            continue
        if low.post.pair != high.post.pair or low.post.label or not high.post.label:
            raise ValueError("Inconsistent paired applications")
        pairs.append((low.post.name, low.post.code, usable[low.post.doc], usable[high.post.doc]))
    return pairs


def same_name(pairs):
    groups = [(code[:4], [(a, 0), (b, 1)]) for _, code, a, b in pairs]
    return {
        "both": len(pairs),
        "names": len({name for name, *_ in pairs}),
        "same_answer": sum(a == b for _, _, a, b in pairs),
        "grant_only": sum(a < b for _, _, a, b in pairs),
        "denial_only": sum(a > b for _, _, a, b in pairs),
        "score": evaluate_groups(groups),
    }


def summarize(frames, responses, hashes, previous, earlier):
    from filing_measurement import flexibility

    result = {}
    all_pairs = []
    first = list(earlier)
    for f in frames:
        n = f.listing
        answers = responses[n]
        if [a.doc for a in answers] != [r.post.doc for r in f.union]:
            raise ValueError("Replication selection changed")
        usable = {a.doc: a.outcome("neither") for a in answers if a.status == "linked"}
        counts = Counter(hashes[n].values())
        unique = {
            k: v
            for k, v in usable.items()
            if hashes[n][k] not in previous and counts[hashes[n][k]] == 1
        }
        paired = paired_names(f, usable)
        all_pairs += paired
        cross = [
            (row.post, usable[row.post.doc])
            for group in f.code
            for row in group
            if row.post.doc in usable
        ]
        if n == 1:
            first.extend(cross)
        result[str(n)] = {
            "attempted": len(f.union),
            "decoded": dict(Counter(a.status for a in answers)),
            "byte_overlap": sum(hashes[n][k] in previous for k in usable),
            "unique_linked": len(unique),
            "codes": different_names(f, usable),
            "unique_codes": different_names(f, unique),
            "paired": same_name(paired),
            "flexibility": flexibility(cross),
            "stress": stress(f.code, usable),
        }
    by_name = {}
    # Frame order is list then normalized name and code. Choose before checking disagreement.
    for p in all_pairs:
        by_name.setdefault(p[0], p)
    result["pooled"] = same_name(all_pairs)
    result["one_group_per_name"] = same_name(list(by_name.values()))
    if len({p.pair for p, _ in first}) != len(first):
        raise ValueError("Expected distinct first applications")
    result["combined_first"] = flexibility(first)
    return result


def manifest(path):
    with tarfile.open(path, "r|xz") as z:
        return json.loads(part(z, "receipts.json", 1_000_000))


def evaluate_replication(root, training, test, earlier):
    frames = [frame(s.n, s.rows, pilot(root, s.n)) for s in (training, test)]
    require(LOCK, lock(frames))
    previous = set()
    hashes = {}
    responses = {}
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    for f in frames:
        n = f.listing
        name = f"replica{n}.tar.xz"
        path = Path(root) / LOCAL / name
        meta = sources()[name]
        if sha(path) != meta["sha256"] or path.stat().st_size != meta["bytes"]:
            raise ValueError("Replication source changed")
        first = manifest(path.with_name(f"forms{n}.tar.xz"))
        previous.update(r["sha256"] for r in first if r["status"] == "pdf")
        hashes[n] = {
            r.post.doc: item["sha256"]
            for r, item in zip(f.union, manifest(path), strict=True)
            if item["status"] == "pdf"
        }
        with tarfile.open(path, "r|xz") as archive:
            responses[n] = decode_archive(archive, n, f.union)
    extra = {f.listing: (f.union, responses[f.listing]) for f in frames}
    return summarize(frames, responses, hashes, previous, earlier), extra


def adverse_costs(group, usable):
    """Smallest total log advantage for each number of extra readable forms.

    A newly revealed denial most hurts the alternative when it reports no
    source. A newly revealed grant most hurts when it reports an alternative.
    For fixed margins except the number of claims, changing one answer
    increases the log normalizer ratio by between zero and log(3). Couple
    adjacent uniform assignments by adding a uniformly chosen remaining claim.
    """
    known = [(usable[r.post.doc], r.post.label) for r in group if r.post.doc in usable]
    n = len(known)
    g = sum(y for _, y in known)
    m = sum(x for x, _ in known)
    h = sum(x * y for x, y in known)
    extra_g = sum(r.post.label for r in group) - g
    extra_d = len(group) - n - extra_g
    out = [float("inf")] * (extra_g + extra_d + 1)
    for i in range(extra_g + 1):
        for j in range(extra_d + 1):
            value = group_gain(n + i + j, g + i, m + j, h)
            out[i + j] = min(out[i + j], value)
    return out


def stress(groups, usable):
    """Undo the sign by extra selective linking, or remove each name in turn."""
    import numpy as np

    worst = np.zeros(1)
    names = set()
    observed = []
    for group in groups:
        entries = [
            (r.post.name, usable[r.post.doc], r.post.label) for r in group if r.post.doc in usable
        ]
        observed.append(entries)
        names.update(a for a, _, _ in entries)
        costs = adverse_costs(group, usable)
        updated = np.full(len(worst) + len(costs) - 1, np.inf)
        for k, value in enumerate(costs):
            chunk = updated[k : k + len(worst)]
            np.minimum(chunk, worst + value, out=chunk)
        worst = updated
    reversal = np.flatnonzero(worst <= 1e-12)
    shifts = []
    for name in sorted(names):
        total = 0.0
        used = 0
        for block in observed:
            kept = [(x, y) for a, x, y in block if a != name]
            n = len(kept)
            m = sum(x for x, _ in kept)
            g = sum(y for _, y in kept)
            if 0 < m < n and 0 < g < n:
                total += group_gain(n, g, m, sum(x * y for x, y in kept))
                used += n
        if used:
            shifts.append(total / used)
    return {
        "total_advantage": worst[0],
        "minimum_extra_to_reverse": int(reversal[0]) if len(reversal) else None,
        "unlinked": len(worst) - 1,
        "worst_full_per_row": worst[-1] / sum(map(len, groups)),
        "names": len(names),
        "deletions": len(shifts),
        "leave_name": [min(shifts), max(shifts)] if shifts else None,
    }
