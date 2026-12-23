"""Verify the private files behind the producer judgments without fetching anything."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
RECORDS = json.loads((HERE / "producers.json").read_text())


def verify(root):
    checked = 0
    for product in RECORDS["products"]:
        for position, item in enumerate(product["evidence"], 1):
            suffix = ".pdf" if urlparse(item["url"]).path.endswith(".pdf") else ".html"
            path = root / f"{product['hs92']}-{position}{suffix}"
            with path.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != item["sha256"]:
                    raise ValueError(f"Changed source {path}")
            checked += 1
    if checked != 6:
        raise ValueError(f"Expected six producer records, got {checked}")
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    count = verify(parser.parse_args().root)
    print(f"Verified {count} documents for {len(RECORDS['products'])} products")
