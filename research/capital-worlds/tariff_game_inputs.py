"""Recover the frozen menu and add 2017–18 changes from the same BACI zip."""

import hashlib
import logging
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from zipfile import ZipFile

from tariff_inputs import HERE, TRAIN, build, china, verify
from tariff_rank import check, encode, hashes, rank
from tariff_score import resolve

from data.evidence import anchors, archived, read


@dataclass
class Flows:
    bilateral: float = 0.0
    outside: float = 0.0
    top: float = 0.0
    suppliers: int = 0
    tonnes: float = 0.0
    missing: bool = False
    exports: float = 0.0
    us_imports: float = 0.0
    reverse: float = 0.0

    def update(self, i, j, value, quantity):
        if i == b"842":
            self.exports += value
            if j == b"156":
                self.bilateral += value
        if j == b"156" and i != b"842" and value > 0:
            self.outside += value
            self.top = max(self.top, value)
            self.suppliers += 1
            if quantity in (b"NA", b""):
                self.missing = True
            else:
                self.tonnes += float(quantity)
        if j == b"842":
            self.us_imports += value
            if i == b"156":
                self.reverse += value

    def features(self):
        market = self.bilateral + self.outside
        return [
            math.log1p(self.bilateral),
            math.log1p(self.suppliers),
            self.top / self.outside if self.outside else 1.0,
            self.bilateral / market if market else 0.0,
            self.bilateral / self.exports if self.exports else 0.0,
        ]


def annual(z, year):
    if year not in (2017, 2018):
        raise ValueError("No later trade")
    stats = defaultdict(Flows)
    stamp = str(year).encode()
    with z.open(f"BACI_HS17_Y{year}_V202601.csv") as f:
        if f.readline().strip() != b"t,i,j,k,v,q":
            raise ValueError("BACI layout")
        for line in f:
            if b",156," not in line and b",842," not in line:
                continue
            t, i, j, k, v, q = line.strip().split(b",")
            if j not in (b"156", b"842") and i != b"842":
                continue
            if t != stamp or len(k) != 6:
                raise ValueError("BACI key")
            stats[k.decode()].update(i, j, float(v), q)
    return stats


def measures(x, a, b):
    base = a.features()
    if any(abs(u - x[i]) > 1e-10 for u, i in zip(base, (0, 1, 2, 3, 6), strict=True)):
        raise ValueError("2017 extraction disagrees with original")
    missing = a.missing or b.missing
    delta = 0 if missing else math.log1p(b.tonnes) - math.log1p(a.tonnes)
    outside = 0.5 if missing else (1 + a.tonnes) / (2 + a.tonnes + b.tonnes)
    dependence = (x[3] + x[4]) / 2
    vulnerability = (math.sqrt((x[6] + x[7]) / 2) + min(1, x[0] / math.log(100001))) / 2
    prior = 0.1 + 0.7 * (dependence + 10 / (10 + a.suppliers) + outside) / 3
    change = [y - z for y, z in zip(b.features(), base, strict=True)]
    change.extend((delta, int(missing), int(b.bilateral == 0)))
    reverse = [f.reverse / f.us_imports if f.us_imports else None for f in (a, b)]
    return {"v": vulnerability, "p": prior, "change": change, "reverse": reverse}


def rebuild(base):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    root = base / "tariff-test/v1"
    verify(root)
    info, inputs = build(root)
    training, scores = rank(inputs)
    receipt = {
        "sha256": hashlib.sha256(encode(scores)).hexdigest(),
        "files": hashes(),
        "sample": info,
        "training": training,
    }
    check(receipt, scores)
    for key, record in read(HERE / "target-calendar.json")["documents"].items():
        anchors(archived(base / "tariff-calendar/v1", key, record), record, compact=True)
    anchors(
        root / "us4.pdf",
        {
            "format": "pdf",
            "checks": [
                {"page": 2, "text": "less than 75 percent"},
                {"page": 2, "text": "75 percent or greater"},
            ],
        },
    )
    if tuple(TRAIN) != ("jul", "aug", "sep1", "sep2", "sep3", "sep4"):
        raise ValueError("Annex order changed")
    counts = [Counter(k[:6] for k in china(root / (name + ".pdf"), n)) for name, n in TRAIN.items()]
    with ZipFile(root / "baci.zip") as z:
        readme = z.read("Readme.txt")
        if (
            b"Version: 202601" not in readme
            or b"thousand USD and quantities in metric tons" not in readme
        ):
            raise ValueError("BACI version or units")
        a, b = annual(z, 2017), annual(z, 2018)
    for row, score in zip(inputs, scores, strict=True):
        code = row["hs"]
        history = [c[code] for c in counts]
        if any(history) != row["hit"] or any(history[:2]) != row["first"]:
            raise ValueError("Wrong eligibility")
        row.update(
            history=history, trade=score["scores"]["trade"], **measures(row["x"], a[code], b[code])
        )
    verify(root, outcomes=True)
    labeled, _ = resolve(inputs, china(root / "sept19.pdf", 1717), china(root / "dec19.pdf", 3361))
    labels = [1 if r["early"] else 2 if r["named"] else 0 for r in labeled]
    return inputs, labels
