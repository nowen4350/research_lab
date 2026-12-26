"""Frozen pilot cities, training sample, peer choice and portfolio predictions."""

import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

PILOTS = {
    ("PGE", "CONTRA COSTA", "PLEASANT HILL"): "2020-11-03",
    ("SCE", "RIVERSIDE", "MENIFEE"): "2021-05-04",
    ("PGE", "SAN JOAQUIN", "STOCKTON"): "2021-07-01",
}
# Other Californian locations explicitly named in the 2022 review, footnote 3.
EXCLUDE = {"CALISTOGA", "PINOLE", "SAN JOAQUIN", "SAN PABLO", "TRACY"}
START = 2017 * 12 + 9
UNKNOWN = "?"
type City = tuple[str, str, str]
type Portfolio = Counter[str]


def month(day: date) -> int:
    return day.year * 12 + day.month - 1


def license_id(raw: str) -> str:
    m = re.fullmatch(r"([0-9]+)(?:\.0+)?", raw.strip())
    if m and 10_000 <= int(m[1]) <= 99_999_999:
        return str(int(m[1]))
    return UNKNOWN


@dataclass(frozen=True)
class Approval:
    city: City
    period: int
    firm: str
    watts: int
    key: str


def classify(r: dict[str, str], source: str) -> Approval | str:
    if r["Utility"].strip().upper() != source:
        raise ValueError("wrong utility")
    if r["Customer Sector"].strip().upper() != "RESIDENTIAL":
        return "sector"
    if r["Technology Type"].strip().upper() != "SOLAR PV":
        return "technology"
    if r["Preceding Id"].strip():
        return "prior"
    if r["Self Installer"].strip().upper() != "NO":
        return "installer"
    place = (source, r["Service County"].strip().upper(), r["Service City"].strip().upper())
    if not all(place):
        return "geography"
    if not r["App Approved Date"].strip():
        return "date"
    when = date.fromisoformat(r["App Approved Date"].strip())
    size = r["System Size DC"].strip()
    if not size:
        return "size"
    dc = Decimal(size)
    if not dc.is_finite() or not 0 < dc <= 10:
        return "size"
    watts = int((dc * 1000).to_integral_value(rounding=ROUND_HALF_UP))
    if not watts:
        return "size"
    key = r["Application Id"].strip()
    if not key:
        raise ValueError("missing application ID")
    return Approval(place, month(when), license_id(r["CSLB Number"]), watts, key)


def records(path: Path, report: Counter):
    """Stream two utilities. Never use phone numbers, addresses or installer names."""
    with ZipFile(path) as z:
        for source in ("PGE", "SCE"):
            [member] = [
                k
                for k in z.namelist()
                if k.split("/")[-1].startswith(source + "_") and k.lower().endswith(".csv")
            ]
            seen = set()
            with (
                z.open(member) as binary,
                io.TextIOWrapper(binary, encoding="latin-1", newline="") as handle,
            ):
                reader = csv.reader(handle, strict=True)
                fields = next(reader)
                if len(set(fields[:32])) != 32:
                    raise ValueError("unexpected header")
                for row in reader:
                    if len(row) == 1 and row[0].startswith("Generated "):
                        report["footer"] += 1
                        continue
                    if len(row) != len(fields):
                        raise ValueError((member, reader.line_num, len(row), len(fields)))
                    report["rows"] += 1
                    item = classify(dict(zip(fields[:32], row[:32], strict=True)), source)
                    if isinstance(item, str):
                        report[item] += 1
                        continue
                    if item.key in seen:
                        raise ValueError("duplicate eligible application")
                    seen.add(item.key)
                    report["eligible"] += 1
                    yield item
    if not report["eligible"]:
        raise ValueError("empty data")


@dataclass
class Frame:
    volume: dict[City, Portfolio]
    applications: Counter[City]

    def leaders(self, k: City, n: int = 5) -> tuple[str, ...]:
        return top(self.volume[k], n)

    def outside(self, k: City) -> Portfolio:
        total = Counter()
        for other, row in self.volume.items():
            if other[1] != k[1]:
                total.update(row)
        return total

    def peers(self, k: City) -> list[City]:
        def distance(other):
            a, b = self.volume[k].total(), self.volume[other].total()
            return Fraction(max(a, b), min(a, b)), other

        pool = [
            o
            for o in self.volume
            if o[:2] == k[:2]
            and o not in PILOTS
            and o[2] not in EXCLUDE
            and self.applications[o] >= 40
            and len(self.leaders(o)) == 5
        ]
        peers = sorted(pool, key=distance)[:2]
        if len(peers) != 2:
            raise ValueError("two peers required")
        return peers


def top(vol: Portfolio, n: int) -> tuple[str, ...]:
    return tuple(sorted((k for k in vol if k != UNKNOWN), key=lambda k: (-vol[k], k))[:n])


def train(rows) -> Frame:
    frame = Frame({}, Counter())
    for i in rows:
        if START <= i.period < START + 12:
            frame.volume.setdefault(i.city, Counter())[i.firm] += i.watts
            frame.applications[i.city] += 1
    return frame


def share(vol: Portfolio, k: str) -> Fraction:
    return Fraction(vol[k], vol.total())


def predict(frame: Frame, k: City):
    """Exact shares. The sums include unassigned watts."""
    local = frame.volume[k]
    outside = frame.outside(k)
    return {
        s: (share(local, s), share(outside, s), (share(local, s) + share(outside, s)) / 2)
        for s in sorted(set(local) | set(outside))
    }


def loss(prediction, actual: Portfolio) -> tuple[Fraction, ...]:
    """Total variation against all licenses, including new ones."""
    keys = set(actual) | set(prediction)
    zero = (Fraction(),) * 3
    return tuple(
        sum(abs(prediction.get(s, zero)[i] - share(actual, s)) for s in keys) / 2 for i in range(3)
    )


def delta(observed: list[Fraction]) -> Fraction:
    """Pilot change less the average of the two neighboring changes."""
    pilot, a, b = observed
    return pilot - (a + b) / 2


def score(frame: Frame, data: dict[tuple[City, int], Portfolio]):
    """Period -1 ends immediately before launch and +1 begins a month after launch."""
    rows = {}
    for k in PILOTS:
        markets = [k, *frame.peers(k)]
        effects = {}
        for label in ("L", "X"):
            changes = []
            for place in markets:
                group = frame.leaders(place) if label == "L" else top(frame.outside(place), 10)
                periods = [data[place, time] for time in [-1, 1]]
                prior, after = [Fraction(sum(v[s] for s in group), v.total()) for v in periods]
                changes.append(after - prior)
            effects[label] = delta(changes)
        local, _, mixture = loss(predict(frame, k), data[k, 1])
        effects["M"] = local - mixture
        rows[k[2]] = effects
    verdict = {}
    for label in ("L", "X", "M"):
        t = Fraction(1, 100) if label == "M" else Fraction()
        values = [r[label] for r in rows.values()]
        if len(values) != 3:
            raise ValueError("three pilots required")
        verdict[label] = sum(values) > 3 * t and sum(v > t for v in values) >= 2
    return rows, verdict


def digest(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def freeze(frame: Frame) -> dict:
    private = []
    cities = {}
    for k, day in PILOTS.items():
        for city in [k, *frame.peers(k)]:
            forecast = predict(frame, city)
            if any(sum(v) != 1 for v in zip(*forecast.values(), strict=True)):
                raise ValueError("predictions do not sum to one")
            local = frame.leaders(city)
            away = top(frame.outside(city), 10)
            if len(local) != 5 or len(away) != 10:
                raise ValueError("missing leaders")
            private.append([city, local, away, [[s, *map(str, v)] for s, v in forecast.items()]])
            cities[city[2]] = {
                "pilot": k[2],
                "launch": day,
                "utility": city[0],
                "county": city[1],
                "rows": frame.applications[city],
                "watts": frame.volume[city].total(),
                "unassigned_watts": frame.volume[city][UNKNOWN],
                "portfolio_size": len(forecast),
            }
    if len(cities) != 9:
        raise ValueError("markets overlap")
    return {
        "markets": cities,
        "portfolio_sha256": digest(private),
        "predictions": {
            "L": "local five gain share relative to peers",
            "X": "outside ten gain share relative to peers",
            "M": "half outside forecast beats local by over one TV point",
        },
    }


def prepare(path: Path):
    report = Counter()
    frame = train(records(path, report))
    base = Path(__file__).parent
    return frame, {
        **freeze(frame),
        "raw_rows": dict(report),
        "before_sha256": sha(path),
        "screen_sha256": sha(Path(__file__)),
        "plan_sha256": sha(base / "protocol.md"),
    }


if __name__ == "__main__":
    print(json.dumps(prepare(Path(sys.argv[1]))[1], indent=2, sort_keys=True))
