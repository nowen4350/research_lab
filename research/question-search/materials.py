"""Pinned NIST inputs. Fetch the search inputs separately from the judgments."""

import argparse
import hashlib
import os
import subprocess
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

BASE = "https://trec.nist.gov/data/clinical/"
INPUTS = {
    "docnos-2014.txt": "e0856c403fcf1e222aa61a08700552d22eca3a3efacc27ddd4cf03ebc6a60970",
    "topics-2014.xml": "8fa33d3a258da436c05d6009fc5713cc56038cc488535e52eccd6c19a11fc9e9",
    "topics-2015-A.xml": "511f8992b7b2676a14a14cf556b2995a1084004691f2e7c031151d3eeac4e59c",
    "topics-2015-B.xml": "7bc4bbe801f9d1ada3574aa7be5a8b0ccd20594a957f6feda38f378e93ff67ee",
}
NEEDS = ("diagnosis", "test", "treatment")
TRANSFER = "topics-2016-summaries.xml"
ORIGINAL = "167541d16ab0986fd36045fb4e1104fccb6c8df18e1842b7ee448e7639479767"
SUMMARIES = "c097f5710a9a2d4d2d91b6ddf99144610d774757df9bfe51ebb42c10a12033dc"


def pins(transfer):
    return INPUTS | {TRANSFER: SUMMARIES} if transfer else INPUTS


def summaries(data):
    """Only write the type, number and short summary. Discard all other fields."""
    root = ElementTree.Element("topics")
    for t in ElementTree.fromstring(data).findall("topic"):
        topic = ElementTree.SubElement(
            root, "topic", number=t.attrib["number"], type=t.attrib["type"]
        )
        ElementTree.SubElement(topic, "summary").text = t.findtext("summary", "").strip()
    return ElementTree.tostring(root, encoding="utf-8")


def download(name, digest):
    source = "topics2016.xml" if name == TRANSFER else name
    data = subprocess.check_output(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--retry",
            "2",
            "--max-time",
            "60",
            BASE + source,
        ]
    )
    if name == TRANSFER:
        if hashlib.sha256(data).hexdigest() != ORIGINAL:
            raise ValueError("The upstream 2016 topics have changed")
        data = summaries(data)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Upstream file changed. Review {name} before using it.")
    return data


def checked(folder, pins, *, fetch=False):
    for name, digest in pins.items():
        path = folder / name
        if fetch and not path.exists():
            data = download(name, digest)
            folder.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as output:
                output.write(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Input mismatch in {name}")


def topics(path):
    result = {}
    for topic in ElementTree.parse(path).getroot().findall("topic"):
        number = int(topic.attrib["number"])
        summary = topic.findtext("summary", "").strip()
        if not summary or number in result:
            raise ValueError("Missing summary or duplicate topic")
        result[number] = (topic.attrib["type"], summary, topic.findtext("diagnosis", "").strip())
    if set(result) != set(range(1, 31)) or Counter(t[0] for t in result.values()) != {
        k: 10 for k in NEEDS
    }:
        raise ValueError(f"Unexpected topic coverage in {path.name}")
    return result


def load(folder, *, transfer=False):
    checked(folder, pins(transfer))
    ids = (folder / "docnos-2014.txt").read_text().splitlines()
    if len(ids) != 733328 or len(set(ids)) != len(ids) or any(str(int(i)) != i for i in ids):
        raise ValueError("Expected 733,328 distinct numeric PMC IDs")
    earlier = topics(folder / "topics-2014.xml")
    a, b = topics(folder / "topics-2015-A.xml"), topics(folder / "topics-2015-B.xml")
    for i, (kind, summary, extra) in b.items():
        if a[i] != (kind, summary, "") or bool(extra) != (kind != "diagnosis"):
            raise ValueError("Task B must add only working diagnoses to test and treatment topics")
    cases = {(year, i): v for year, group in [(2014, earlier), (2015, b)] for i, v in group.items()}
    if any(v[2] for v in earlier.values()) or len({s for _, s, _ in cases.values()}) != 60:
        raise ValueError("Check case overlap or unexpected diagnosis fields")
    if transfer:
        new = {(2016, i): v for i, v in topics(folder / TRANSFER).items()}
        unique = {" ".join(s.casefold().split()) for _, s, _ in (cases | new).values()}
        if len(unique) != 90 or any(v[2] for v in new.values()):
            raise ValueError("Overlapping cases or extra context in transfer test")
        return ids, new
    return ids, cases


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--transfer",
        action="store_true",
        help="prepare only the short 2016 summaries for the transfer test",
    )
    args = parser.parse_args()
    checked(args.folder, pins(args.transfer), fetch=True)
    eligible, cases = load(args.folder, transfer=args.transfer)
    print(f"Checked {len(eligible):,} eligible IDs and {len(cases)} distinct summaries.")
