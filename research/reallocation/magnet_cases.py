"""Verify the selected administrative case summaries independently of trade volumes."""

import argparse
from pathlib import Path

from data.evidence import anchors, archived, read


def verify(root):
    documents = read(Path(__file__).with_suffix(".json"))["documents"]
    if set(documents) != {"suzhou", "ningbo", "pudong"}:
        raise ValueError("Expected three case summaries")
    for name, record in documents.items():
        anchors(archived(root, name, record), record, compact=True)
    count = sum(len(d["checks"]) for d in documents.values())
    print(f"Verified {len(documents)} case summaries and {count} passages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    verify(parser.parse_args().root)
