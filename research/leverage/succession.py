"""Replay the reviewed PRC handovers, roster and conditional comparisons. No network."""

import argparse
import hashlib
import json
import logging
import re
from datetime import date, datetime
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

from data.evidence import Text, anchors, normalized, read

HERE = Path(__file__).parent
CUTOFF = date(2026, 12, 26)
# Match only the reported vacancies in this cohort. A different slate needs a new review.
REMOVALS = {"lish": "third", "miao": "partyzhang", "statezhang": "partyzhang", "remove": "plenum"}


def passages(docs, key):
    return normalized(" ".join(c["text"] for c in docs[key]["checks"]))


def roster(docs):
    """Join the original two rolls, then match each state removal to Party confirmation."""
    party = passages(docs, "first")
    army = passages(docs, "army")
    deputies, members = re.findall(r"([\u4e00-\u9fff、]+)为中华人民共和国中央军事委员会", army)
    chair = re.search(r"主席(\w+)的提名", army)[1]
    slate = [chair, *deputies.split("、"), *members.split("、")]
    original = "主 席 " + chair + " 副主席 " + " ".join(slate[1:])
    if len(set(slate)) != 7 or len(slate) != 7 or original not in party:
        raise ValueError("Party and state CMC cohorts differ")
    removed = set()
    for notice, confirmation in REMOVALS.items():
        names = re.findall(r"免去(\w+?)的中华人民共和国中央军事委员会", passages(docs, notice))
        # A plenum may promote one official and confirm another's expulsion.
        # Match only the reviewed expulsion clause, never every name in the notice.
        expelled = [c["text"] for c in docs[confirmation]["checks"] if c["text"].startswith("给予")]
        if not names or len(expelled) != 1:
            raise ValueError(f"Missing removal in {notice}")
        for name in names:
            if name in removed or name not in slate or name not in expelled[0]:
                raise ValueError(f"Unmatched removal in {notice}")
            removed.add(name)
    remaining = set(slate) - removed
    standing = docs["first"]["checks"][0]["text"].split()
    if (
        remaining != {"习近平", "张升民"}
        or len(standing) != 7
        or len(set(standing)) != 7
        or "、".join(standing[1:]) not in passages(docs, "triple")
        or standing[0] != "习近平"
    ):
        raise ValueError("Recheck December officeholders")
    return remaining, set(standing)


def dated(docs, key):
    value = passages(docs, key)
    y, m, d = re.search(r"(\d{4})年(\d+)月(\d+)日", value).groups()
    return date(int(y), int(m), int(d))


def intervals(docs):
    # Years correspond to the 16th and 18th Party Congresses in the chronology.
    dates = re.findall(r"(\d+)月(\d+)日 中共十[六八]届一中全会", passages(docs, "chronicle"))
    hu, xi = (date(y, int(m), int(d)) for y, (m, d) in zip((2002, 2012), dates, strict=True))
    hu_state = dated(docs, "huarmy")
    xi_state = dated(docs, "xivote")
    referral = passages(docs, "legis")
    year = int(re.search(r"(\d{4})-12-30", referral)[1])
    month, day = re.search(r"北京(\d+)月(\d+)日讯", referral).groups()
    draft = date(year, int(month), int(day))
    return {
        "Hu": [(when - hu).days for when in [dated(docs, "huvote"), dated(docs, "hup"), hu_state]],
        "Xi": [(when - xi).days for when in [xi_state, xi, xi_state]],
        "referral_to_state_chair": (hu_state - draft).days,
        "state_chair_to_law": (dated(docs, "asu") - hu_state).days,
    }


def duration(docs):
    """Conditional fitted survival. Distinguish the two relative denominators."""
    values = re.findall(r"0\.\d+", passages(docs, "tenure"))
    new, old = map(Fraction, values)
    gap = new - old
    return tuple(float(round(100 * x, 1)) for x in (gap, gap / old, gap / new))


def ballot(docs):
    """Apply the NPC rules to the March 2023 roll only."""
    text = passages(docs, "ballot")
    attendance = re.search(r"应出席代表(\d+)人,出席(\d+)人", text)
    support = re.search(r"均获得全部(\d+)张赞成票", text)
    if not attendance or not support:
        raise ValueError("Incomplete NPC ballot report")
    due, present = map(int, attendance.groups())
    yes = int(support[1])
    quorum, majority = (2 * due + 2) // 3, due // 2 + 1
    if not (due > 0 and quorum <= present <= due and majority <= yes <= present):
        raise ValueError("Inconsistent NPC attendance or votes")
    return due, present, yes, quorum, majority


def chooses(margin, reward, friction, response_cost, response_benefit, response_burden):
    """Complete information. Counterparty can respond only after adoption. Both hold on ties."""
    responds = response_benefit > response_burden
    return margin + reward - friction > responds * response_cost


def compare(docs):
    remaining, standing = roster(docs)
    if remaining & standing != {"习近平"}:
        raise ValueError("Changed overlap between CMC and Standing Committee")
    lags = intervals(docs)
    if lags != {
        "Hu": [120, 674, 849],
        "Xi": [119, 0, 119],
        "referral_to_state_chair": 74,
        "state_chair_to_law": 1,
    }:
        raise ValueError("Changed transition dates")
    if duration(docs) != (12, 33.8, 25.3):
        raise ValueError("Changed survival comparisons")
    if ballot(docs) != (2977, 2952, 2952, 1985, 1489):
        raise ValueError("Changed NPC election totals")
    # Xi baseline, lower and higher coordination burdens, credible response.
    examples = [(0, 0, 2), (2, 0, 2), (2, 2, 2), (2, 0, 0)]
    if [chooses(-1, b, f, 2, 1, c) for b, f, c in examples] != [False, True, False, False]:
        raise ValueError("Changed choice in response example")
    print("7 Standing Committee members, 5 of 7 original CMC members removed, 1 overlapping")
    print("Elapsed days", lags)
    print("2023 NPC deputies, attending, votes per post, quorum, majority", *ballot(docs))
    print("Conditional on dispute, points and relative percentages", *duration(docs))
    print("4 illustrative choices checked")


def library(rows, filters, snapshots):
    queries = []
    for row in rows:
        q = row["query"]["q"]
        if row["query"] != {**filters, "q": q} or snapshots != {
            k: v["snapshot"] for k, v in row["sources"].items()
        }:
            raise ValueError("Changed library snapshot or filters")
        queries.append({"q": q, "total": row["total"], "ids": [h["ref"] for h in row["hits"]]})
    return queries


def check(ledger):
    docs = ledger["documents"]
    queries = ledger["library"]["queries"]
    if (
        ledger["as_of"] != "2026-12-26 America/Chicago"
        or len({row["q"] for row in queries}) != 12
        or sum(row["total"] for row in queries) != 8
        or any(row["total"] != len(row["ids"]) for row in queries)
        or len(docs) != 74
        or len({doc["sha256"] for doc in docs.values()}) != 74
        or sum(len(doc["checks"]) for doc in docs.values()) != 203
    ):
        raise ValueError("Check ledger coverage")
    for key, doc in docs.items():
        stamp = datetime.fromisoformat(doc["retrieved"])
        if (
            not re.fullmatch("[a-z_]+", key)
            or not doc["url"].startswith(("https://", "http://"))
            or doc["bytes"] < 1
            or not re.fullmatch("[0-9a-f]{64}", doc["sha256"])
            or stamp.tzinfo is None
            or stamp.astimezone(ZoneInfo("America/Chicago")).date() != CUTOFF
            or doc["format"] not in {"html", "source", "pdf", "doc"}
            or not doc["locator"]
            or not doc["checks"]
            or any(
                not c["text"].strip() or (doc["format"] == "pdf" and c["page"] < 1)
                for c in doc["checks"]
            )
        ):
            raise ValueError(f"Check metadata for {key}")
    print("12 library queries, 8 hits, 74 source records and 203 passage references")
    compare(docs)


def verified(path, row):
    raw = path.read_bytes()
    if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError(f"Changed input {path.name}")
    return raw


def verify_source(path, doc):
    raw = verified(path, doc)
    if doc["format"] == "pdf":
        anchors(path, doc, compact=True)
        return
    if doc["format"] == "doc":
        # Binary Word 97. Check literal ASCII runs without executing or converting the file.
        if any(c["text"].encode("ascii") not in raw for c in doc["checks"]):
            raise ValueError(f"Missing English passage in {path.name}")
        return
    text = raw.decode(doc.get("encoding", "utf-8"))
    if doc["format"] == "html":
        parser = Text()
        parser.feed(text)
        parser.close()
        text = " ".join(parser.parts)
    value = normalized(text, compact=True)
    if any(normalized(c["text"], compact=True) not in value for c in doc["checks"]):
        raise ValueError(f"Missing passage in {path.name}")


def replay(root, ledger):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    info = ledger["library"]
    lines = verified(root / "search.jsonl", info).splitlines()
    if library(map(json.loads, lines), info["filters"], info["snapshots"]) != info["queries"]:
        raise ValueError("Changed search results")
    for key, doc in ledger["documents"].items():
        verify_source(root / key, doc)
    print("Verified 75 files, all 203 passage checks and 12 library result sets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, help="directory holding saved source responses")
    parser.add_argument("--source", help="show locator, URL and checks for one ledger key")
    args = parser.parse_args()
    ledger = read(HERE / "succession.json")
    if args.source:
        if args.source not in ledger["documents"]:
            parser.error("unknown source key")
        print(json.dumps(ledger["documents"][args.source], ensure_ascii=False, indent=2))
        return
    check(ledger)
    if args.raw:
        replay(args.raw, ledger)


if __name__ == "__main__":
    main()
