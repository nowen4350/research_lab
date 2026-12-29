"""Bilateral magnets in kilograms. Keep country of origin separate from destination."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile

from research.reallocation.trade_tape import CHINA, member, sha, tables

assign = import_module("research.trade-stop.shipment_matching").assign
HERE = Path(__file__).resolve().parent
RESULT = HERE / "magnet_results.json"
JAPAN = b"5880"
ND = b"8505110070"
SM = b"8505110050"
CODES = {b"85051100" + suffix for suffix in (b"10", b"30", b"50", b"70", b"90")}
FIELDS = (
    "GEN_QY1",
    "GEN_QY2",
    "CON_QY1",
    "CON_QY2",
    "GEN_VAL",
    "AIR_VAL",
    "VES_VAL",
    "AIR_WGT",
    "VES_WGT",
)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def mode_check(row):
    """Dollar sums test coverage only. Matching values need not mean matching loads."""
    uncovered = row["GEN_VAL"] - row["AIR_VAL"] - row["VES_VAL"]
    gross = row["AIR_WGT"] + row["VES_WGT"]
    if uncovered or row["GEN_VAL"] <= 0 or gross <= 0:
        return 0
    return max(0, row["GEN_QY2"] - gross)


def values(row, fields):
    data = Counter({k: int(row[fields[k + "_YR"]]) for k in FIELDS})
    data["month_kg"] = int(row[fields["GEN_QY2_MO"]])
    return data


def read_us(path):
    period = ("20" + path.stem[4:]).encode()
    target = {}
    totals = defaultdict(Counter)
    by = defaultdict(lambda: defaultdict(Counter))
    flags = defaultdict(Counter)
    with ZipFile(path) as z:
        names = {r[:4]: r[11:].strip() for r in z.read(member(z, "COUNTRY.TXT")).splitlines()}
        require(
            names[CHINA] == b"CHINA" and names[JAPAN] == b"JAPAN" and names[b"4280"] == b"GERMANY",
            "Origin key",
        )
        s, table, length = tables(z, "IMP_COMM")
        for row in z.read(table).splitlines():
            code = row[s["COMMODITY"]]
            if not code.startswith(b"850511"):
                continue
            require(
                len(row) == length
                and code not in target
                and row[s["YEAR"]] + row[s["MONTH"]] == period,
                "Commodity header",
            )
            require(
                [row[s[k]].strip() for k in ("UNIT_QY1", "UNIT_QY2")] == [b"NO", b"KG"],
                "Unit drift",
            )
            if code in (ND, SM):
                label = b"NEODYMIUM-IRON-BORON" if code == ND else b"SAMARIUM-COBALT"
                require(label in row[s["COMM_DESC"]], "Material changed")
            target[code] = values(row, s)
        require(set(target) == CODES, "Review changing US heading")
        f, detail, size = tables(z, "IMP_DETL")
        require(f["COMMODITY"] == slice(0, 10), "Check detail layout")
        count = selected = 0
        with z.open(detail) as stream:
            for row in stream:
                count += 1
                if not row.startswith(b"850511"):
                    continue
                code, country = row[:10], row[f["CTY_CODE"]]
                require(
                    code in CODES
                    and country in names
                    and len(row) == size + 2
                    and row.endswith(b"\r\n")
                    and row[f["YEAR"]] + row[f["MONTH"]] == period,
                    "Detail identifier",
                )
                selected += 1
                v = values(row, f)
                by[code][country].update(v)
                totals[code].update(v)
                flags[code][country] += mode_check(v)
        require(
            count * (size + 2) == detail.file_size and totals == target,
            "Reconcile all codes and quantities",
        )
    return period.decode(), count, selected, summarize_us(by, flags)


def summarize_us(by, flags):
    out = {}
    for label, codes in (("nd", [ND]), ("sm", [SM]), ("metal", sorted(CODES))):
        combined = defaultdict(Counter)
        for code in codes:
            for country, row in by[code].items():
                combined[country].update(row)
        world = Counter()
        for row in combined.values():
            world.update(row)
        cn, jp = combined[CHINA], combined[JAPAN]
        out[label] = {
            "consumption_kg": world["CON_QY2"],
            "china_kg": cn["CON_QY2"],
            "other_kg": world["CON_QY2"] - cn["CON_QY2"],
            "japan_kg": jp["CON_QY2"],
            "germany_kg": combined[b"4280"]["CON_QY2"],
            "general_kg": world["GEN_QY2"],
            "china_general_kg": cn["GEN_QY2"],
            "japan_general_kg": jp["GEN_QY2"],
            "japan_month_kg": jp["month_kg"],
            "japan_shipping_kg": jp["VES_WGT"] + jp["AIR_WGT"],
            "japan_unassigned_value": jp["GEN_VAL"] - jp["AIR_VAL"] - jp["VES_VAL"],
            "japan_flag_kg": sum(flags[c][JAPAN] for c in codes),
            "flag_kg": sum(sum(flags[c].values()) for c in codes),
        }
        if label != "metal":
            out[label].update(pieces=world["CON_QY1"], china_pieces=cn["CON_QY1"])
    return out, {k.decode(): v["CON_QY2"] for k, v in by[ND].items() if k != CHINA}


def read_japan(path):
    year, side = path.stem.split("-")
    flow = "1" if side == "exports" else "2"
    report = {}
    masked = None
    with path.open(encoding="ascii", newline="") as f:
        for row in csv.DictReader(f):
            k = row["Country"]
            hidden = flow == "1" and k == "304" and row["HS"] == "'85XXXXXXA'"
            if not hidden and not row["HS"].startswith("'850511"):
                continue
            require(
                (hidden or row["HS"] == "'850511000'")
                and row["Unit2"] == "KG"
                and row["Year"] == year
                and row["Exp or Imp"] == flow
                and (masked is None if hidden else k not in report),
                "Japan scope",
            )
            q = [int(row["Quantity2-" + m]) for m in MONTHS]
            require(min(q) >= 0 and sum(q) == int(row["Quantity2-Year"]), "Japan annual sum")
            if hidden:
                masked = q
            else:
                report[k] = q
    require("304" in report and "105" in report, "Japan partners")
    require(flow == "2" or masked is not None, "Check confidential export line")
    return report, masked


def gross_net(a, b):
    """Summing only gains can give a replacement even if total availability fell."""
    deltas = [b.get(k, 0) - a.get(k, 0) for k in a.keys() | b.keys()]
    return {
        "added": sum(max(0, v) for v in deltas),
        "lost": sum(max(0, -v) for v in deltas),
        "net": sum(deltas),
    }


def unpaired(receipts, current, prior, carry):
    """Reserve every eligible dispatch for this window."""
    if not 0 <= carry <= len(prior) or min([receipts, *current, *prior]) < 0:
        raise ValueError("Invalid quantities or carry")
    return max(0, receipts - sum(current) - sum(prior[len(prior) - carry :]))


def match(sent, arrived, lag):
    """Use the existing flow and its separately checked cover, in integer kg."""
    require(
        len(sent) == 22 and len(arrived) == 10, "Need Jan 2025 through Oct 2026 and ten US months"
    )
    supplied = dict(enumerate(sent, -11))
    demand = dict(enumerate(arrived, 1))
    possible, _, blocked = assign(supplied, demand, 0, lag)
    return {"missing_kg": sum(arrived) - possible, "binding_months": sorted(blocked)}


def build(root):
    manifest = json.loads((HERE / "magnet_files.json").read_text())["documents"]
    for name, record in manifest.items():
        require(sha(root / name) == record["sha256"], "Changed input " + name)
    paths = sorted(root / k for k in manifest if k.endswith(".ZIP"))
    require(len(paths) == 16 and len(manifest) == 22, "Input coverage")
    us, indices, trade, masked = {}, {}, {}, {}
    scanned = used = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for key, n, m, (row, other) in pool.map(read_us, paths):
            us[key] = row
            indices[key] = other
            scanned += n
            used += m
    for year in ("2024", "2025", "2026"):
        outbound, masked[year] = read_japan(root / (year + "-exports.csv"))
        inbound, _ = read_japan(root / (year + "-imports.csv"))
        trade[year] = outbound["304"]
        for key, row in us.items():
            if not key.startswith(year):
                continue
            end = int(key[-2:])
            row["jp"] = {
                "from_china": sum(inbound["105"][:end]),
                "from_world": sum(sum(q[:end]) for q in inbound.values()),
                "to_us": sum(outbound["304"][:end]),
                "masked_chapter_to_us": sum(masked[year][:end]),
                "to_world": sum(sum(q[:end]) for q in outbound.values()),
            }
    deltas = {}
    for first, last in [
        ("202412", "202512"),
        ("202410", "202510"),
        ("202410", "202610"),
        ("202510", "202610"),
    ]:
        deltas[first + "_" + last] = gross_net(indices[first], indices[last])
    last = us["202610"]
    gap = {
        kind: {
            str(m): unpaired(last[kind]["japan_general_kg"], trade["2026"][:10], trade["2025"], m)
            for m in (0, 1, 2, 3, 6, 12)
        }
        for kind in ("nd", "metal")
    }
    timing = {}
    sent = trade["2025"] + trade["2026"][:10]
    hidden = masked["2025"] + masked["2026"][:10]
    for kind in ("nd", "metal"):
        arrived = [us[f"2026{m:02}"][kind]["japan_month_kg"] for m in range(1, 11)]
        timing[kind] = {
            "observed_kg": sum(arrived),
            "revisions_kg": last[kind]["japan_general_kg"] - sum(arrived),
        }
        for variant, supply in (
            ("visible", sent),
            ("all_masked", [x + y for x, y in zip(sent, hidden, strict=True)]),
        ):
            timing[kind][variant] = {
                str(lag): match(supply, arrived, lag) for lag in (0, 1, 2, 3, 6, 12)
            }
    return {
        "timing": timing,
        "detail_rows": scanned,
        "selected": used,
        "months": us,
        "other_nd_kg": deltas,
        "unpaired_kg": gap,
        "early_2024_kg": max(0, sum(trade["2024"][:9]) - us["202412"]["metal"]["japan_general_kg"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = build(args.root)
    if args.save:
        with args.save.open("x") as out:
            out.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    else:
        require(json.loads(RESULT.read_text()) == result, "Rebuilt values differ")
    print(
        "Magnet checks",
        len(result["months"]),
        "periods",
        result["detail_rows"],
        "detail rows,",
        result["selected"],
        "in HS 850511",
    )
