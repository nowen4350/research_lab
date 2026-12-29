"""Eligibility and economic covariates. This module never reads a request workbook."""

import json
import logging
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from research.reallocation.trade_tape import CHINA, ZERO, member, read_month, sha, tables

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "filing-inputs.json"
LOCAL = Path("filing-signals/v1/inputs")
TAPES = Path("reallocation/v1")
MENUS = {1: (818, 1665), 2: (279, 413)}
YEARS = ("1612", "1712", "1804")


def inventory():
    docs = json.loads(CATALOG.read_text())["documents"]
    pins = {}
    for key, meta in docs.items():
        kind = meta["format"]
        base = TAPES if kind == "zip" else LOCAL
        if (
            Path(key).name != key
            or Path(key).suffix.lower() != "." + kind
            or not re.fullmatch(r"[0-9a-f]{64}", meta["sha256"])
            or not meta["url"].startswith("https://")
            or meta["bytes"] <= 0
        ):
            raise ValueError("Invalid input metadata")
        pins[str(base / key)] = meta["sha256"]
    if len(pins) != 33:
        raise ValueError("Incomplete inventory")
    return pins


def checked(root, key):
    meta = json.loads(CATALOG.read_text())["documents"][key]
    path = Path(root) / (TAPES if meta["format"] == "zip" else LOCAL) / key
    if path.stat().st_size != meta["bytes"] or sha(path) != meta["sha256"]:
        raise ValueError(f"Input changed: {key}")
    return path


def pages(root, stem):
    from pypdf import PdfReader

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    return [p.extract_text() for p in PdfReader(checked(root, stem + ".pdf")).pages]


def tariff_lines(actions):
    """Independently read enacted enumerations and description tables. No proposed lines."""
    if 'deleting "9033.00" and inserting "9033.00.90"' not in " ".join(actions[2][-1].split()):
        raise ValueError("Missing Annex C correction to note 20(b)")
    out = {}
    pattern = r"\d{4}\.\d\d\.\d\d"
    for n, (a, b, end, length) in {1: (4, 9, 37, 47), 2: (3, 5, 15, 16)}.items():
        doc = actions[n]
        enum = "\n".join(doc[a:b])
        desc = "\n".join(doc[b:end])
        if len(doc) != length or f"9903.88.0{n}" not in enum:
            raise ValueError("Action pages or heading changed")
        codes = [c for c in re.findall(rf"\b{pattern}\b", enum) if c < "9800"]
        if n == 1:
            if len(re.findall(r"\b9033\.00(?!\.)\s", enum)) != 1:
                raise ValueError("Unresolved chapter 90 heading")
            codes.append("9033.00.90")
        named = re.findall(rf"(?m)^[ \t]*({pattern})\b", desc)
        if len(codes) != MENUS[n][0] or set(named) != set(codes) or len(set(named)) != len(codes):
            raise ValueError("Annex A and B mismatch")
        out[n] = {c.replace(".", "") for c in codes}
    if out[1] & out[2]:
        raise ValueError("Overlapping eligibility")
    return out


def concordance(archive):
    """Read the schedule, including lines absent from the imports-for-consumption data."""
    with ZipFile(archive) as z:
        rows = z.read(member(z, "CONCORD.TXT")).splitlines()
        if not rows or any(len(r) != 235 or not r[:10].isdigit() for r in rows):
            raise ValueError("Invalid Census concordance layout")
        codes = {r[:10].decode(): (r[10:160].strip(), r[210:213].strip()) for r in rows}
        if len(codes) != len(rows):
            raise ValueError("Duplicate Census code")
        return codes


def districts(archive):
    """Check activity totals for all origins, then retain China's district breakdown."""
    with ZipFile(archive) as z:
        f, table, _ = tables(z, "IMP_COMM")
        with z.open(table) as fp:
            target = {r[f["COMMODITY"]]: int(r[f["CARDS_YR"]]) for r in fp}
        f, table, _ = tables(z, "IMP_DETL")
        cards = Counter()
        china_cards = Counter()
        ports = defaultdict(Counter)
        with z.open(table) as fp:
            for row in fp:
                code = row[f["COMMODITY"]]
                count = int(row[f["CARDS_YR"]])
                cards[code] += count
                if row[f["CTY_CODE"]] == CHINA:
                    china_cards[code] += count
                    ports[code][row[f["DIST_ENTRY"]]] += int(row[f["CON_VAL_YR"]])
        if cards.keys() != target.keys() or any(cards[c] != n for c, n in target.items()):
            raise ValueError("Card count reconciliation")
    return china_cards, ports, sum(cards.values())


def hhi(values):
    total = sum(values)
    return sum((v / total) ** 2 for v in values) if total else 0.0


def contraction(previous, current, comparable):
    if not comparable or previous + current == 0:
        return 0.5, True
    return (1 + previous) / (2 + previous + current), False


@dataclass(frozen=True)
class Market:
    code: str
    china: int
    outside: int
    cards: int
    ports: int
    port_hhi: float
    origins: int
    origin_hhi: float
    suffixes: int
    contraction: float
    no_quantity: bool
    changed: bool

    @property
    def share(self):
        total = self.china + self.outside
        return self.china / total if total else 0.5

    @property
    def prior(self):
        return 0.1 + 0.7 * (self.share + 10 / (10 + self.origins) + self.contraction) / 3

    def activity(self):
        return [
            math.log1p(self.china),
            math.log1p(self.outside),
            math.log1p(self.cards),
            math.log1p(self.ports),
            self.port_hhi,
            math.log1p(self.suffixes),
            float(self.china == 0),
            float(self.outside == 0),
            float(self.changed),
        ]

    def full(self):
        return [
            *self.activity(),
            self.share,
            math.log1p(self.origins),
            self.origin_hhi,
            self.contraction,
            float(self.no_quantity),
            self.prior,
        ]


def outside_quantity(cells):
    return sum(row[1] for origin, row in cells.items() if origin != CHINA)


def market(code, breadth, old, recent, schedule, cards, districts):
    china = recent.get(CHINA, ZERO)[3]
    values = [row[3] for k, row in recent.items() if k != CHINA and row[3] > 0]
    ports = [v for v in districts.values() if v > 0]
    if sum(ports) != china or cards < 0:
        raise ValueError("District totals disagree")
    changed = schedule["1712"].get(code) != schedule["1804"][code]
    comparable = (
        not changed
        and schedule["1612"].get(code) == schedule["1712"][code]
        and bool(schedule["1712"][code][1])
    )
    change, missing = contraction(outside_quantity(old), outside_quantity(recent), comparable)
    return Market(
        code,
        china,
        sum(values),
        cards,
        len(ports),
        hhi(ports),
        len(values),
        hhi(values),
        breadth,
        change,
        missing,
        changed,
    )


def prepare(root):
    paths = {y: checked(root, f"IMDB{y}.ZIP") for y in YEARS}
    schedule = {k: concordance(v) for k, v in paths.items()}
    lines = tariff_lines({n: pages(root, f"action{n}") for n in MENUS})
    codes = {n: sorted(c for c in schedule["1804"] if c[:8] in hs) for n, hs in lines.items()}
    breadth = Counter(c[:8] for group in codes.values() for c in group)
    for n, group in codes.items():
        if {c[:8] for c in group} != lines[n] or len(group) != MENUS[n][1]:
            raise ValueError("Incomplete menu")
    old = read_month(Path(root) / TAPES, "201612")
    recent = read_month(Path(root) / TAPES, "201712")
    cards, ports, card_total = districts(paths["1712"])
    menus = {}
    for n, group in codes.items():
        menus[n] = [
            market(
                c,
                breadth[c[:8]],
                old.origin.get(c.encode(), {}),
                recent.origin.get(c.encode(), {}),
                schedule,
                cards[c.encode()],
                ports[c.encode()],
            )
            for c in group
        ]
    checks = {
        "2016": old.checks,
        "2017": recent.checks,
        "card_total": card_total,
        "schedules": {k: len(v) for k, v in schedule.items()},
    }
    return menus, checks
