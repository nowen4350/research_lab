"""Separate product counts, trade deflators and US assembly equivalents. See stop180.md."""

from dataclasses import dataclass
from fractions import Fraction as Q
from statistics import median
from zipfile import ZipFile

from stop180_inputs import BRIDGE, HORIZON

from research.reallocation.trade_tape import CHINA, ZERO, difference, member, read_month, tables

GEAR = ("8708401110", "8708401150")
HORN = "8512300020"
MAGNET = "8505110070"
COBALT = "8505110050"
MEXICO, VIETNAM = b"2010", b"5520"
WINDOW = 184  # May to October inclusive
YEARS = (2023, 2024, 2025, 2026)


def sector(code):
    """The commodity's producing industry. This does not identify the US buyer."""
    if code.startswith("3254"):
        return "C21"
    for key, (_, terms) in BRIDGE.items():
        if any(code.startswith(t) for t in terms.split() if not t.startswith("-")):
            return key
    return None


@dataclass(frozen=True)
class Line:
    label: tuple  # description, primary unit, NAICS and end use
    china: int
    world: int
    cval: int
    wval: int
    vn: int
    mx: int

    @property
    def unit(self):
        return self.label[1]

    @property
    def industry(self):
        return sector(self.label[2])

    @property
    def parts(self):
        return self.label[3].startswith(("1", "302"))


def labels(path):
    with ZipFile(path) as z:
        names = {r[:4]: r[11:].strip() for r in z.read(member(z, "COUNTRY.TXT")).splitlines()}
        if names[MEXICO] != b"MEXICO" or names[VIETNAM] != b"VIETNAM":
            raise ValueError("Check origin codes")
        f, pack, length = tables(z, "CONCORD")
        result = {}
        with z.open(pack) as data:
            for row in data:
                code = row[:10]
                if (
                    len(row) != length + 2
                    or not row.endswith(b"\r\n")
                    or not code.isdigit()
                    or code in result
                ):
                    raise ValueError("Check Census concordance")
                result[code] = tuple(
                    row[f[k]].strip().decode("latin1")
                    for k in ("ABBREVIATN", "UNIT_QT1", "NAICS", "END_USE")
                )
    return result


def window(root, year):
    tapes = []
    concord = []
    counts = {}
    for mm in ("04", "10"):
        period = f"{year}{mm}"
        name = f"IMDB{period[2:]}.ZIP"
        folder = root / ("reallocation/v1" if mm == "04" and year < 2026 else "stop180/raw")
        tape = read_month(folder, period)
        tapes.append(tape)
        counts[period] = tape.checks
        concord.append(labels(folder / name))
    data = difference(tapes[1], tapes[0])
    lines = {}
    same = 0
    for k, legs in sorted(data.origin.items()):
        label = concord[0].get(k)
        if label is None or concord[1].get(k) != label:
            continue
        if label[:2] != tuple(s.decode("latin1") for s in data.legend[k]):
            raise ValueError("Conflicting commodity label or unit")
        same += 1
        if any(r[1] < 0 or r[3] < 0 for r in legs.values()):
            continue
        # Entries for consumption, by origin. Negative revisions removed at the line level.
        china = legs.get(CHINA, ZERO)
        lines[k.decode()] = Line(
            label,
            china[1],
            sum(v[1] for v in legs.values()),
            china[3],
            sum(v[3] for v in legs.values()),
            legs.get(VIETNAM, ZERO)[1],
            legs.get(MEXICO, ZERO)[1],
        )
    return lines, {
        "tapes": counts,
        "same_title_unit": len(data.legend),
        "same_mapping": same,
        "retained": len(lines),
    }


def balanced(lines):
    """Equalize unit values *within* each HTS line only. Never sum unrelated quantities."""
    valid = [r for r in lines if r.unit in ("NO", "KG") and r.world > 0 and r.wval > 0]
    value = sum(r.wval for r in valid)
    cn = sum(r.cval for r in valid)
    if not valid or cn == 0 or cn == value:
        return {"coded": len(lines), "matched": len(valid), "conversion": None}
    v = cn / value
    q = sum(r.wval * r.china / r.world for r in valid) / value
    if not 0 < q < 1:
        raise ValueError("Review quantity and value denominators")
    return {
        "coded": len(lines),
        "matched": len(valid),
        "value_covered_pct": round(100 * value / sum(r.wval for r in lines), 3),
        "cn_value_pct": round(100 * v, 3),
        "cn_equalized_pct": round(100 * q, 3),
        "conversion": round(q * (1 - v) / (v * (1 - q)), 6),
    }


def convert(panel):
    groups = {code: [] for code in BRIDGE}
    for line in panel.values():
        key = line.industry
        if key:
            groups[key].append(line)
    return {
        k: {"all": balanced(g), "industrial_parts": balanced([x for x in g if x.parts])}
        for k, g in groups.items()
    }


def clip(value):
    return min(1, max(value, 0))


def shift(old, new, unit, *, parts=False):
    """Net non-China growth vs lost China quantities. A negative offset counts as zero."""
    pairs = [
        (x, new[c])
        for c, x in old.items()
        if c in new
        and x.label == new[c].label
        and x.unit == unit
        and x.industry
        and (not parts or x.parts)
    ]
    exposed = [(a, b) for a, b in pairs if a.china >= 1000 and 4 * a.china >= a.world]
    hit = [(a, b) for a, b in exposed if 10 * b.china <= 7 * a.china]
    if not hit:
        raise ValueError("No matched displacement observations")
    gains = []
    conservative = []
    for a, b in hit:
        lost = a.china - b.china
        gain = b.world - a.world + lost
        gains.append(clip(gain / lost))
        suspect = max(0, b.vn - a.vn) + max(0, b.mx - a.mx)
        conservative.append(clip((gain - suspect) / lost))
    return {
        "matched": len(pairs),
        "exposed": len(exposed),
        "large_drop": len(hit),
        "zero_offset": gains.count(0),
        "full_offset": gains.count(1),
        "median_offset_pct": round(100 * median(gains), 3),
        "without_vn_mx_gains_pct": round(100 * median(conservative), 3),
    }


def assemblies(path):
    """Fed G.17 physical total. Reported monthly in millions at annual rates."""
    result = {}
    for row in path.read_text(encoding="latin1").splitlines():
        cells = row.split()
        if cells[:1] != ['"TOTASS"'] or int(cells[1]) not in YEARS:
            continue
        year = int(cells[1])
        rates = [Q(v) for v in cells[6:12]]
        if len(rates) != 6 or year in result or min(rates) <= 0:
            raise ValueError("Review monthly assembly rates")
        result[year] = sum(rates) * 10**6 / 12
    if set(result) != set(YEARS):
        raise ValueError("Missing reference assemblies")
    return result


def count_test(panel, units):
    """No overtime. Each missing whole component can strand at most one distinct vehicle
    if no other line is disrupted. This is an attribution cap, not a China-wide cap."""
    if any(panel[c].unit != "NO" for c in (*GEAR, HORN, MAGNET, COBALT)):
        raise ValueError("Wrong component unit")
    info = {"assemblies_184d": round(units), "assemblies_180d": round(units * HORIZON / WINDOW)}
    for key, ids in (
        ("two_gearbox_codes", GEAR),
        ("horns", (HORN,)),
        ("sintered_ndfeb", (MAGNET,)),
        ("sintered_smco", (COBALT,)),
    ):
        cn = sum(panel[k].china for k in ids)
        total = sum(panel[k].world for k in ids)
        row = {"cn_count": cn, "all_imports": total, "cn_pct": round(100 * cn / total, 4)}
        if key in ("two_gearbox_codes", "horns"):
            row["assembly_cap_pct"] = round(float(100 * min(1, cn / units)), 4)
            row["assembly_cap_180d"] = round(min(units, cn) * HORIZON / WINDOW)
        info[key] = row
    return info


def trade(root):
    units = assemblies(root / "stop180/raw/auto_nsa.txt")
    out = {}
    previous = None
    for year in YEARS:
        data, checks = window(root, year)
        row = {"coverage": checks, "counts": count_test(data, units[year])}
        feed = {}
        for k, unit in [("2818101000", "T"), ("2849201000", "KG")]:
            line = data[k]
            if line.unit != unit:
                raise ValueError("Check crude feed unit")
            factor = 1000 if unit == "KG" else 1
            feed[k] = {
                "cn_t": line.china / factor,
                "world_t": line.world / factor,
                "cn_pct": round(100 * line.china / line.world, 4),
            }
        row["feed"] = feed
        if year == 2024:
            row["equalization"] = convert(data)
        if previous:
            row["offsets"] = {
                u + suffix: shift(previous, data, u, parts=p)
                for u in ("NO", "KG")
                for p, suffix in ((False, ""), (True, "_industrial_parts"))
            }
        out[str(year)] = row
        previous = data
    return out
