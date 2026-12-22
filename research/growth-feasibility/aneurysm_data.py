"""Read the public aneurysm scans from a pinned msm source package. Standard library only."""

import bz2
import gzip
import hashlib
import lzma
import struct
import tarfile
from collections import defaultdict
from pathlib import Path

SOURCE = "https://cran.r-project.org/src/contrib/msm_1.9.tar.gz"
SHA256 = "efff200254c31f8c92f94bcdd1bba0094a82e1fb6c592aafc8eb71ba43c1c2ba"
MEMBER = "msm/data/msmdata.rda"
ROWS, PEOPLE = 4337, 838
NA_INT = -(2**31)


class Reader:
    """The small part of R's XDR serialization that plain data frames use."""

    def __init__(self, raw):
        if raw[:7] not in (b"RDX2\nX\n", b"RDX3\nX\n"):
            raise ValueError("expected an XDR rda file")
        self.raw, self.at, self.refs = raw, 7, []
        version = self.ints(3)[0]
        if version == 3:
            self.take(self.ints(1)[0])

    def take(self, size):
        part = self.raw[self.at : self.at + size]
        if size < 0 or len(part) != size:
            raise ValueError("truncated rda file")
        self.at += size
        return part

    def ints(self, count):
        return struct.unpack(f">{count}i", self.take(4 * count))

    def item(self):
        flags = self.ints(1)[0]
        kind, has_attr, has_tag = flags & 255, flags & 512, flags & 1024
        if kind in (254, 242, 253, 251, 241):  # NULL and fixed environments
            return None
        if kind == 255:
            return self.refs[(flags >> 8 or self.ints(1)[0]) - 1]
        if kind == 1:
            self.refs.append(self.item())
            return self.refs[-1]
        if kind == 9:
            size = self.ints(1)[0]
            return None if size == -1 else self.take(size).decode("utf-8", "replace")
        if kind == 2:  # pairlist, returned as a dict of tagged values
            pairs = {}
            while kind == 2:
                if has_attr:
                    self.item()
                tag = self.item() if has_tag else None
                pairs[tag] = self.item()
                flags = self.ints(1)[0]
                kind, has_attr, has_tag = flags & 255, flags & 512, flags & 1024
            if kind != 254:
                raise ValueError("unsupported pairlist")
            return pairs
        if kind == 238:  # compact form, such as 1:n
            info, state, _ = self.item(), self.item(), self.item()
            if "compact_intseq" not in info.values():
                raise ValueError("unsupported compact vector")
            size, start, step = (int(v) for v in state)
            return [start + step * i for i in range(size)]
        if kind not in (10, 13, 14, 16, 19):
            raise ValueError(f"unsupported R type {kind}")
        size = self.ints(1)[0]
        if kind in (10, 13):
            values = [None if v == NA_INT else v for v in self.ints(size)]
        elif kind == 14:
            values = list(struct.unpack(f">{size}d", self.take(8 * size)))
        else:
            values = [self.item() for _ in range(size)]
        attrs = self.item() if has_attr else {}
        if kind == 19 and attrs.get("names"):
            return dict(zip(attrs["names"], values, strict=True))
        return values


def unpack(blob):
    for magic, opener in ((b"\x1f\x8b", gzip), (b"BZh", bz2), (b"\xfd7zXZ", lzma)):
        if blob.startswith(magic):
            return opener.decompress(blob)
    return blob


def load(path):
    """Return {person: [(age, diameter), ...]} sorted by age, after checking the pin."""
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != SHA256:
        raise ValueError("the package does not match the pinned digest")
    with tarfile.open(path) as archive:
        frame = Reader(unpack(archive.extractfile(MEMBER).read())).item()["aneur"]
    people = defaultdict(list)
    for person, age, size in zip(
        frame["ptnum"], frame["age"], frame["diam"], strict=True
    ):
        people[int(person)].append((float(age), float(size)))
    if (sum(map(len, people.values())), len(people)) != (ROWS, PEOPLE):
        raise ValueError("unexpected row or participant count")
    return {person: sorted(scans) for person, scans in people.items()}


def held_out(person):
    """A fixed half of participants, chosen without looking at any measurement."""
    return hashlib.sha256(f"growth-aneurysm-v1:{person}".encode()).digest()[0] < 128
