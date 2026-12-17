"""Fetch the NIST Precision Medicine topics and judgments, with fixed input hashes."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from urllib.request import urlopen

BASE = "https://trec.nist.gov/data/precmed/"
QRELS = {
    2017: "qrels-final-abstracts.txt",
    2018: "qrels-treceval-abstracts-2018-v2.txt",
    2019: "qrels-treceval-abstracts.2019.txt",
}
HASHES = {
    "topics2017.xml": "a232b78b297525609b60436ff6453c517baf4d50f1a45099aeb66d1e17d1d109",
    "topics2018.xml": "0990b834f25d9667570c3d622bebd70b82f71f5928065aa13f9535e0cf5fe51c",
    "topics2019.xml": "6478a0e1798f944997df36e62e57ea4e98fc2a0e018e9892bfeaa98f4d4280b9",
    QRELS[2017]: "113ff0a2a17c69b11cc4f1abb4b50354f9e9f4cc978523018e1912adb3ff850b",
    QRELS[2018]: "e5db00c0f1d9f973a8933b2c841ee740dd437d66e38592631e00931ec8da8a8e",
    QRELS[2019]: "5c563bc20eb6e7e3941a799fd2a8a47e9058ae8bb7acbe510609ede4e8331412",
}


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, digest in HASHES.items():
        file = folder / name
        if file.exists():
            data = file.read_bytes()
        else:
            time.sleep(0.6)
            with urlopen(BASE + name, timeout=45) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Changed input {name}. Review the new release before using.")
        if not file.exists():
            file.write_bytes(data)
    pmids = {
        int(i)
        for file in QRELS.values()
        for row in (folder / file).read_text().splitlines()
        if (i := row.split()[2]).isdigit()
    }
    if not pmids:
        raise ValueError("No numeric PMIDs")
    (folder / "pmids.json").write_text(json.dumps(sorted(pmids)))
    print(len(pmids), "unique numeric PMIDs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    prepare(parser.parse_args().folder)
