"""Reconstruct pre-outcome product inputs. Leave both Chinese 2019 lists unopened."""

import csv
import hashlib
import io
import math
import re
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import xlrd
from openpyxl import load_workbook
from pypdf import PdfReader

from data.evidence import anchors, read

HERE = Path(__file__).parent
TRAIN = {"jul": 545, "aug": 333, "sep1": 2493, "sep2": 1078, "sep3": 974, "sep4": 662}


def verify(root, outcomes=False):
    docs = read(HERE / "target-inputs.json")["documents"]
    checked = []
    for name, record in docs.items():
        if (name in {"sept19.pdf", "dec19.pdf"}) != outcomes:
            continue
        path = root / name
        with path.open("rb") as f:
            if (
                path.stat().st_size != record["bytes"]
                or hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]
            ):
                raise ValueError(name)
        if record.get("checks"):
            anchors(path, record)
        checked.append(name)
    if not checked:
        raise ValueError("No sources")


def elections(root):
    with (root / "state.txt").open(encoding="latin1") as f:
        states = {
            r["STUSAB"]: r["STATE"]
            for r in csv.DictReader(f, delimiter="|")
            if int(r["STATE"]) < 57 and r["STUSAB"] != "DC"
        }
    votes = {}
    book = load_workbook(root / "fec.xlsx", read_only=True, data_only=True)
    try:
        for r in book["2016 US House Results by State"].values:
            party = str(r[10]).strip().split("/")[0]
            if r[1] not in states or r[21] != "W" or party not in ("R", "D", "DFL"):
                continue
            if "UNEXPIRED" in str(r[3]):
                continue
            district = states[r[1]] + str(r[3]).strip()[:2]
            # Runoff, fusion ticket, otherwise general-election winner's percentage.
            share = r[18] or r[20] or r[16]
            if r[15] == "Unopposed":
                share = 1
            if district == "4207" and share is None and r[15] == 225678:
                # Missing formula result. Division by PA-07 District Votes in the same sheet.
                share = r[15] / 379649
            if district in votes or not 0 < share <= 1:
                raise ValueError(district)
            votes[district] = (party == "R", share <= 0.55)
    finally:
        book.close()
    if len(votes) != 435 or sum(r for r, _ in votes.values()) != 241:
        raise ValueError("House seat check", len(votes), sum(r for r, _ in votes.values()))
    return votes


def districts(root, votes):
    """Read just STATEFP, COUNTYFP and CD115FP from this Census dBase table."""
    with ZipFile(root / "county.zip") as z:
        raw = z.read("cb_2016_us_county_within_cd115_500k.dbf")
    size = int.from_bytes(raw[8:10], "little")
    stride = int.from_bytes(raw[10:12], "little")
    schema = [(raw[i : i + 11].split(b"\0")[0], raw[i + 16]) for i in (32, 64, 96)]
    if schema != [(b"STATEFP", 2), (b"COUNTYFP", 3), (b"CD115FP", 2)]:
        raise ValueError("Unexpected dBase columns")
    out = defaultdict(set)
    for j in range(int.from_bytes(raw[4:8], "little")):
        idx = size + j * stride
        if raw[idx] != 32:
            raise ValueError("Unexpected dBase record")
        area = raw[idx + 1 : idx + 8].decode()
        seat = area[:2] + area[5:]
        if seat in votes:
            out[area[:5]].add(seat)
    if set.union(*out.values()) != votes.keys():
        raise ValueError("District coverage")
    return out


def geography(root):
    votes = elections(root)
    counties = districts(root, votes)
    # Establishment counts avoid imputing employment in suppressed cells.
    by_industry = defaultdict(lambda: defaultdict(int))
    skipped = 0
    with ZipFile(root / "co.zip") as z, z.open("cbp16co.txt") as f:
        for row in csv.DictReader(io.TextIOWrapper(f)):
            n = row["naics"]
            if not re.fullmatch(r"3[123]\d{4}", n):
                continue
            county = row["fipstate"] + row["fipscty"]
            if county not in counties:
                skipped += int(row["est"])
                continue
            by_industry[n][county] += int(row["est"])
    result = {}
    for n, locations in by_industry.items():
        total = sum(locations.values())
        whole = {k: v for k, v in locations.items() if len(counties[k]) == 1}
        if len(whole) < 5 or sum(whole.values()) < 20:
            continue
        stats = [math.log1p(total), sum(whole.values()) / total]
        for sample in (whole, locations):
            score = [0.0] * 3
            for k, count in sample.items():
                for seat in sorted(counties[k]):
                    gop, close = votes[seat]
                    for i, flag in enumerate((gop, close, gop and close)):
                        score[i] += flag * count / len(counties[k])
            stats.extend(s / sum(sample.values()) for s in score)
        result[n] = stats
    return result, {
        "seats": len(votes),
        "close": sum(v for _, v in votes.values()),
        "close_gop": sum(r and v for r, v in votes.values()),
        "counties": len(counties),
        "whole_counties": sum(len(v) == 1 for v in counties.values()),
        "unmapped_establishments": skipped,
        "industries_above_floors": len(result),
    }


def bridge(root):
    s = xlrd.open_workbook(root / "exp.xls").sheet_by_name("expconcord17")
    if (s.cell_value(0, 0), s.cell_value(0, 7)) != ("commodity", "naics"):
        raise ValueError("Schedule B layout")
    group = defaultdict(set)
    for row in range(1, s.nrows):
        code, naics = s.cell_value(row, 0), s.cell_value(row, 7)
        if re.fullmatch(r"\d{10}", code):
            group[code[:6]].add(naics)
    return {
        k: next(iter(v))
        for k, v in group.items()
        if len(v) == 1 and re.fullmatch(r"3[123]\d{4}", next(iter(v)))
    }


def trade(root):
    """2017 only. Bilateral reconciled flows, thousands of dollars and metric tonnes."""
    imports = defaultdict(dict)
    exports = defaultdict(dict)
    with ZipFile(root / "baci.zip") as z, z.open("BACI_HS17_Y2017_V202601.csv") as f:
        if f.readline().strip() != b"t,i,j,k,v,q":
            raise ValueError("BACI layout")
        for line in f:
            if b",156," not in line and b",842," not in line:
                continue
            t, i, j, k, v, q = line.strip().split(b",")
            if j != b"156" and i != b"842":
                continue
            if t != b"2017" or len(k) != 6:
                raise ValueError("BACI key")
            value = (float(v), None if q in (b"NA", b"") else float(q))
            if j == b"156":
                imports[k.decode()][i] = value
            if i == b"842":
                exports[k.decode()][j] = value
    result = {}
    for k, origins in imports.items():
        if b"842" not in origins:
            continue
        usd, tonnes = origins[b"842"]
        if usd <= 0:
            continue
        destinations = exports[k]
        if destinations[b"156"] != (usd, tonnes):
            raise ValueError("Inconsistent flow")
        alt = [v for i, (v, _) in origins.items() if i != b"842" and v > 0]
        stats = [math.log1p(usd), math.log1p(len(alt)), max(alt) / sum(alt) if alt else 1.0]
        for others in (origins, destinations):
            share = usd / sum(v for v, _ in others.values())
            known = all(q is not None for _, q in others.values()) and (tonnes or 0) > 0
            weight_share = tonnes / sum(q for _, q in others.values()) if known else share
            stats.extend([share, weight_share, int(not known)])
        result[k] = stats
    return result


def china(path, count):
    text = "\n".join(p.extract_text() for p in PdfReader(path).pages)
    lines = re.findall(r"(?m)^\s*(\d{1,4})[ \t]+(\d{8})(?!\d)", text)
    codes = {k for _, k in lines}
    if len(codes) != count or len(lines) != count:
        raise ValueError(path.name, len(codes), len(lines), count)
    return codes


def us_lists(root):
    def pdf(name, intervals):
        pages = PdfReader(root / name).pages
        result = []
        for start, end in intervals:
            text = "\n".join(pages[i - 1].extract_text() for i in range(start, end + 1))
            result.append({"".join(c) for c in re.findall(r"\b(\d{4})\.(\d\d)\.\d\d", text)})
        return result

    (proposal,) = pdf("usprop.pdf", [(3, 76)])
    early, late = pdf("us4.pdf", [(27, 140), (147, 168)])
    return proposal, early, late


def build(root):
    manufacturing = bridge(root)
    geo, info = geography(root)
    flows = trade(root)
    lists = {name: china(root / (name + ".pdf"), count) for name, count in TRAIN.items()}
    first = {i[:6] for key in ("jul", "aug") for i in lists[key]}
    all18 = {i[:6] for group in lists.values() for i in group}
    prop, early, late = us_lists(root)
    rows = []
    for code in sorted(flows.keys() & manufacturing.keys()):
        n = manufacturing[code]
        if n not in geo:
            continue
        rows.append(
            {
                "hs": code,
                "industry": n,
                "x": flows[code] + geo[n],
                "first": int(code in first),
                "hit": int(code in all18),
                "us": [int(code in v) for v in (prop, early, late)],
            }
        )
    info.update(
        {
            "trade": len(flows),
            "exact_manufacturing": len(flows.keys() & manufacturing.keys()),
            "products": len(rows),
            "industries": len({r["industry"] for r in rows}),
            "us_hs6": [len(x) for x in (prop, early, late)],
            "us_both": len(early & late),
            "proposal_only": len(prop - early - late),
            "revised_only": len((early | late) - prop),
            "2018": sum(r["hit"] for r in rows),
            "early_2018": sum(r["first"] for r in rows),
        }
    )
    return info, rows
