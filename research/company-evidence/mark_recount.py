"""Independent raw-record check using streaming Arrow readers, no saved SQL tables."""

import argparse
import json
import os
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as parquet
from mark_inputs import HERE, archives, parts
from mark_records import require

CORPORATE = pa.array(["03", "09", "10", "11", "16", "99"])
AFFILIATES = {
    "AVMAX AIRCRAFT LEASING INC.",
    "DEMATIC CORP",
    "PLANAR SYSTEMS, INC.",
    "PRESTOLITE ELECTRIC INC",
}


def key(name):
    return re.sub("[^A-Z0-9]", "", (name or "").upper())


def count_titles(root, scratch):
    keys = set()
    first = set()
    cases = set()
    party_rows = raw_cases = signs = 0
    for name, path in parts(root, scratch, {"owner", "case_file"}):
        source = parquet.ParquetFile(path)
        if name == "case_file":
            for b in source.iter_batches(columns=["mark_id_char"]):
                raw_cases += len(b)
                signs += len(b) - b.column(0).null_count
            continue
        cols = [
            "serial_no",
            "own_type_cd",
            "own_name",
            "own_entity_cd",
            "own_addr_country_cd",
            "own_nalty_country_cd",
        ]
        for b in source.iter_batches(columns=cols):
            party_rows += len(b)
            china = pc.and_(pc.equal(b.column(4), "CN"), pc.equal(b.column(5), "CN"))
            mask = pc.and_(china, pc.is_in(b.column(3), value_set=CORPORATE))
            serial, role, owner = [c.to_pylist() for c in b.filter(mask).columns[:3]]
            for sn, position, label in zip(serial, role, owner, strict=True):
                k = key(label)
                if k:
                    cases.add(sn)
                    keys.add(k)
                    if position == "10":
                        first.add(k)
    return [party_rows, raw_cases, signs, len(cases), len(keys), len(first)]


def read_csv(path, fields):
    with ZipFile(path) as z:
        for name in z.namelist():
            if not name.lower().endswith(".csv"):
                continue
            with z.open(name) as member:
                reader = csv.open_csv(
                    member,
                    read_options=csv.ReadOptions(block_size=8 << 20),
                    parse_options=csv.ParseOptions(newlines_in_values=True),
                    convert_options=csv.ConvertOptions(
                        include_columns=fields, column_types=dict.fromkeys(fields, pa.string())
                    ),
                )
                yield from reader


def graph_totals(rows):
    """Recount the FY2025 seller and buyer edges independently with Python sets."""
    pairs = set()
    china = set()
    named = set()
    reports = Counter()
    for r in rows:
        b = (r["prime_awardee_uei"] or "").strip().upper()
        s = (r["subawardee_uei"] or "").strip().upper()
        if not re.fullmatch("[A-Z0-9]{12}", s):
            continue
        if r["subawardee_country_code"] in {"CN", "CHN"}:
            china.add(s)
        reports[s] += 1
        if r["subawardee_name"] in AFFILIATES:
            named.add((r["subawardee_name"], s))
        if re.fullmatch("[A-Z0-9]{12}", b):
            pairs.add((b, s))
    examples = {s for _, s in named}
    require(
        len(named) == len(examples) == len(AFFILIATES) and {n for n, _ in named} == AFFILIATES,
        "Affiliate IDs changed",
    )
    removed = china | examples
    lost = [(b, s) for b, s in pairs if b in removed or s in removed]
    return [
        len(pairs),
        sum(reports[s] for s in examples),
        sum(reports[s] for s in examples & china),
        len(lost),
        len({b for b, _ in lost} - removed),
        len(
            {b for b, s in pairs if s != b}
            - removed
            - {b for b, s in pairs if s not in removed and s != b}
        ),
    ]


def count_spending(root):
    totals = Counter()
    options = Counter()
    gross = net = Decimal(0)
    buyers = set()
    fy25 = []
    reports = Counter()
    totals_by_seller = Counter()
    for source, y, path, expected in archives(root):
        prime = source == "prime"
        fields = (
            [
                "recipient_name",
                "recipient_parent_name",
                "award_id_piid",
                "federal_action_obligation",
                "recipient_uei",
                "action_date",
            ]
            if prime
            else [
                "subawardee_name",
                "subaward_amount",
                "subawardee_parent_name",
                "prime_awardee_uei",
                "subawardee_uei",
                "subawardee_country_code",
            ]
        )
        seen = 0
        for rows in read_csv(path, fields):
            seen += len(rows)
            if not prime:
                if y == 2025:
                    fy25.extend(rows.to_pylist())
                for row in rows.filter(
                    pc.is_in(
                        rows.column(0),
                        value_set=pa.array(
                            ["AVMAX AIRCRAFT LEASING INC.", "PRESTOLITE ELECTRIC INC"]
                        ),
                    )
                ).to_pylist():
                    if row["subawardee_name"] == "AVMAX AIRCRAFT LEASING INC.":
                        group = "aircraft"
                    elif row["subawardee_parent_name"] == "ZHONGSHAN BROAD-OCEAN MOTOR CO.,LTD":
                        group = "starters"
                    else:
                        continue
                    reports[group] += 1
                    totals_by_seller[group] += Decimal(row["subaward_amount"])
                continue
            # Literal primary recipient. No title or GLEIF inference here.
            selected = rows.filter(pc.equal(rows.column(0), "DEMATIC CORP"))
            for row in selected.to_pylist():
                amount = Decimal(row["federal_action_obligation"])
                buyers.add(row["recipient_uei"])
                net += amount
                if amount > 0:
                    totals["positive"] += 1
                    gross += amount
                    if row["award_id_piid"] == "W912NW24P0017":
                        options[row["recipient_parent_name"]] += amount
        require(seen == expected and seen > 0, f"Empty or partial {source} {y}")
        totals[source] += seen
        print(source, y, seen, flush=True)
    return [
        totals["prime"],
        totals["sub"],
        len(buyers),
        totals["positive"],
        str(gross),
        str(net),
        len(options),
        str(sum(options.values())),
        reports["aircraft"],
        str(totals_by_seller["aircraft"]),
        reports["starters"],
        str(totals_by_seller["starters"]),
        *graph_totals(fy25),
    ]


def expected_counts(record):
    src = record["source"][0]
    (cn,) = [r for r in record["region"] if r["co"] == "CN"]
    main = record["dematic"][0]
    options = record["dematic_options"][0]
    titles = [
        src["owner_rows"],
        src["cases"],
        src["raw_signs"],
        cn["serials"],
        cn["keys"],
        cn["first_keys"],
    ]
    totals = Counter()
    for r in record["budget"]:
        totals[r["src"]] += r["rows_seen"]
    channels = {row["series"]: row for row in record["channel"]}
    (union,) = [row for row in record["network_removal"] if row["scope"] == "both"]
    spending = [
        totals["prime"],
        totals["sub"],
        main["ids"],
        main["positive"],
        main["positive_total"],
        main["net"],
        options["parents"],
        options["within_window"],
        channels["aircraft"]["reports"],
        channels["aircraft"]["face_total"],
        channels["starters"]["reports"],
        channels["starters"]["face_total"],
        union["before_edges"],
        sum(r["reports"] for r in record["network_affiliates"]),
        sum(r["overlap"] for r in record["network_affiliates"]),
        union["lost_edges"],
        union["affected_primes"],
        union["isolated_primes"],
    ]
    return titles, spending


def scratch_directory():
    base = HERE.parents[1] / ".local/mark-influence/v1"
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    return TemporaryDirectory(dir=base)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--results", type=Path, default=HERE / "mark_results.json")
    args = ap.parse_args()
    os.umask(0o077)
    with scratch_directory() as tmp:
        titles = count_titles(args.root, Path(tmp))
        print("Titles", titles, flush=True)
        spending = count_spending(args.root)
        print("Spending", spending, flush=True)
    require(
        (titles, spending) == expected_counts(json.loads(args.results.read_bytes())),
        "Independent count mismatch",
    )
    print(f"Matched {len(titles) + len(spending)} aggregates")


if __name__ == "__main__":
    main()
