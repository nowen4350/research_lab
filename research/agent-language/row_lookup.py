"""Check a limited set of positive single-row claims without training labels."""

import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from zipfile import ZipFile

from table_checks import DEFAULT, HERE, ROOT, Batch, call, fit, normalized, predict, read

COMPLEX = re.compile(
    r"\b(no|not|never|without|none|except|least|more|less|fewer|than|either|or|"
    r"all|both|only|total|combined|every|between|before|after|average|and|but|"
    r"first|last|second|third|same|different|each|twice|other|overall|there)\b|n't"
)
EXTREME = {
    "most": max,
    "highest": max,
    "largest": max,
    "fewest": min,
    "lowest": min,
    "smallest": min,
}
INTEGER = re.compile(r"0|[1-9][0-9]*")
BLOCK = {
    "true",
    "false",
    "unknown",
    "name",
    "year",
    "team",
    "time",
    "player",
    "number",
    "home",
    "away",
    "round",
    "game",
    "winner",
    "season",
    "list",
    "score",
    "north",
    "south",
    "final",
}


def contains(text, part):
    return bool(part and f" {part} " in f" {text} ")


def verify(lines, claim):
    """Require one binding. Return the operation for later coverage auditing."""
    abstain = ("defer", None)
    if COMPLEX.search(claim) or re.search(r"\d[.,%:/-]|[.,%:/-]\d", claim):
        return abstain
    header, *rows = [[normalized(v) for v in line.split("#")] for line in lines]
    if len(rows) < 2 or not all(len(r) == len(header) for r in rows):
        return abstain
    cells = defaultdict(list)
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            if (
                len(cell) >= 4
                and cell not in BLOCK
                and cell not in header
                and re.fullmatch("[a-z ]+", cell)
                and contains(claim, cell)
            ):
                cells[cell].append((i, j))
    # An embedded surname does not provide a second observation.
    anchors = [
        pos[0]
        for name, pos in cells.items()
        if len(pos) == 1 and not any(name != other and contains(other, name) for other in cells)
    ]
    extremes = set(claim.split()) & EXTREME.keys()
    numbers = re.findall(r"\b[0-9]+\b", claim)
    if len(anchors) == 2 and anchors[0][1] != anchors[1][1] and not numbers and not extremes:
        return "pair", int(anchors[0][0] == anchors[1][0])
    if len(anchors) != 1:
        return abstain
    cols = [j for j in range(len(header)) if all(INTEGER.fullmatch(r[j]) for r in rows)]
    named = [j for j in cols if contains(claim, header[j])]
    options = named or cols
    if len(options) != 1:
        return abstain
    j = options[0]
    values = [int(r[j]) for r in rows]
    actual = values[anchors[0][0]]
    if extremes:
        if len(extremes) != 1 or numbers or not named:
            return abstain
        return "extreme", int(actual == EXTREME[next(iter(extremes))](values))
    if len(numbers) != 1 or not INTEGER.fullmatch(numbers[0]):
        return abstain
    return ("named" if named else "single"), int(actual == int(numbers[0]))


def validation(path):
    digest = hashlib.sha256()
    with ZipFile(path) as z:

        def member(key):
            data = z.read(ROOT + key)
            digest.update(key.encode() + b"\0" + hashlib.sha256(data).digest())
            return data

        pages = json.loads(member("data/table_to_page.json"))
        seen = set(json.loads(member("data/train_id.json"))) | set(
            json.loads(member("data/test_id.json"))
        )
        new = set(json.loads(member("data/val_id.json")))
        if seen & new:
            raise ValueError("Repeated tables")
        known = {k: v[1].strip() for k, v in pages.items() if v[1] and v[1].strip()}
        old = {known[k] for k in seen if k in known}
        data = {}
        for family in (1, 2):
            group = json.loads(member(f"collected_data/r{family}_training_all.json"))
            if group.keys() & data.keys():
                raise ValueError("Duplicate table")
            data.update({k: (family, *v[:2]) for k, v in group.items()})
        used = {normalized(s) for k in seen for s in data[k][1]}
        keep = {k for k in new if k in known and known[k] not in old}
        batches = []
        labels = {}
        repeated = 0
        for k in sorted(keep):
            family, claims, answers = data[k]
            lines = member("data/all_csv/" + k).decode().lower().splitlines()
            items = []
            for i, (text, label) in enumerate(zip(claims, answers, strict=True)):
                text = normalized(text)
                if text in used:
                    repeated += 1
                    continue
                used.add(text)
                ident = f"{k}/{i}"
                items.append((ident, text, None))
                labels[ident] = label
            if items:
                batches.append(Batch(known[k], family, lines, items))
        stats = dict(
            digest=digest.hexdigest(),
            unmapped=len(new - known.keys()),
            overlapping=len(new & known.keys()) - len(keep),
            duplicates=repeated,
            tables=len(batches),
            pages=len({b.page for b in batches}),
            claims=len(labels),
        )
    return batches, labels, stats


def frozen(path):
    train, _, _, stats = read(path)
    if stats != json.loads((HERE / "table-lock.json").read_bytes())["source"]:
        raise ValueError("Wrong training archive")
    batches, labels, counts = validation(path)
    baseline = predict(fit(train), batches)
    start = time.perf_counter()
    answers = {}
    for batch in batches:
        for ident, text, y in batch.items:
            if y is not None:
                raise ValueError("Unmasked claim")
            answers[ident] = (*verify(batch.rows, text), *map(call, baseline[ident]))
    print("Lookup seconds", time.perf_counter() - start, file=sys.stderr)
    lock = dict(
        source=counts,
        protocol=hashlib.sha256((HERE / "lookup-protocol.md").read_bytes()).hexdigest(),
        answers=hashlib.sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest(),
    )
    return lock, batches, labels, answers


if __name__ == "__main__":
    print(json.dumps(frozen(DEFAULT)[0], indent=2))
