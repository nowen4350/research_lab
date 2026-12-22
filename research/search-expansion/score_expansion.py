"""Score the sealed retrieval lists, keeping judgments and IDs private."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from expand import digest

HERE = Path(__file__).resolve().parent


def load_grades(text):
    grades = defaultdict(dict)
    for line in text.splitlines():
        topic, _, doc, grade = line.split()
        t = str(int(topic))
        p = int(doc)
        y = int(grade)
        if y not in (0, 1, 2) or p in grades[t]:
            raise ValueError("Unexpected or duplicate judgment")
        grades[t][p] = y
    return grades


def compare(a, b, grades, cutoff):
    if len(set(a)) != len(a) or len(set(b)) != len(b) or len(a) != len(b):
        raise ValueError("Unequal budget or duplicates")
    left, right = set(a), set(b)
    out = Counter()
    for name, docs in [
        ("text", left),
        ("mixed", right),
        ("removed", left - right),
        ("added", right - left),
    ]:
        out[name + "_slots"] = len(docs)
        out[name + "_unknown"] = sum(p not in grades for p in docs)
        out[name + "_hits"] = sum(grades.get(p, 0) >= cutoff for p in docs)
    base = out["text_hits"] > 0
    new = out["mixed_hits"] > 0
    out.update(
        text_topics=int(base),
        mixed_topics=int(new),
        rescued=int(new and not base),
        lost=int(base and not new),
    )
    out["delta"] = out["added_hits"] - out["removed_hits"]
    out["lower"] = out["delta"] - out["removed_unknown"]
    out["upper"] = out["delta"] + out["added_unknown"]
    return out


def measure(lists, grades, ordered):
    if not grades or not grades.keys() <= lists.keys():
        raise ValueError("Missing topics")
    result = {}
    for cutoff in (2, 1):
        big = Counter()
        small = Counter()
        common = Counter()
        known = 0
        for t, relevance in grades.items():
            row = lists[t]
            text = row["text"]
            mixed = row["references"]
            if (
                len(text) != 100
                or text[:80] != mixed[:80]
                or len(set(mixed) - set(text)) != row["new"]
            ):
                raise ValueError("Wrong exchanges")
            fifth = mixed[80] if row["new"] else text[4]
            shared = ordered[t]
            for arm in ("text", "references"):
                ids = shared[arm]["ids"]
                if len(ids) != 5 or not set(ids) <= set(row[arm]):
                    raise ValueError("Invalid five-paper slice")
                common[arm + "_trial_mentions"] += shared[arm]["mentions"]
                common[arm + "_repeated_trials"] += shared[arm]["repeated"]
            common["new_at_five"] += len(set(shared["references"]["ids"]) - set(text))
            common.update(
                compare(shared["text"]["ids"], shared["references"]["ids"], relevance, cutoff)
            )
            big.update(compare(text, mixed, relevance, cutoff))
            small.update(compare(text[:5], text[:4] + [fifth], relevance, cutoff))
            known += sum(x >= cutoff for x in relevance.values())
        result[str(cutoff)] = {
            "known": known,
            "100": dict(big),
            "5": dict(small),
            "common": dict(common),
        }
    return dict(
        topics=len(lists),
        scored=len(grades),
        judgments=sum(map(len, grades.values())),
        results=result,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    lock = json.loads((HERE / "commitment.json").read_bytes())
    rankings = (args.folder / "rankings.json").read_bytes()
    if (
        digest(rankings) != lock["rankings"]
        or digest((HERE / "protocol.md").read_bytes()) != lock["protocol"]
    ):
        raise ValueError("Changed rankings or protocol")
    grades = (args.folder / "grades.txt").read_bytes()
    five = (args.folder / "five.json").read_bytes()
    if (
        digest(five) != lock["five"]
        or digest((HERE / "ordering.md").read_bytes()) != lock["ordering"]
    ):
        raise ValueError("Changed common ordering")
    report = measure(json.loads(rankings), load_grades(grades.decode()), json.loads(five))
    print(json.dumps(dict(grades_sha256=digest(grades), **report), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
