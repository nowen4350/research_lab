"""Check funding partitions against an independent count of raw Treasury codes."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as csv

from data.funding import catalog, extract, sources
from research.archive_pin import save

HERE = Path(__file__).parent
INPUTS = ("assistance", "nih-links", "nih-projects-fy2016", "nih-projects-fy2019")
# USAspending's grant_type_mapping. Count independently of the projection filter.
EXPECTED = {"02", "03", "04", "05", "F001", "F002"}


def census(path, ref):
    """Read two columns directly from a verified archive. Flag unexpected grant labels."""
    sources.checked(path, ref)
    fields = ["assistance_type_code", "assistance_type_description"]
    codes = Counter()
    with sources.members(path) as archive:
        for name in archive.namelist():
            with archive.open(name) as fp:
                reader = csv.open_csv(
                    fp,
                    read_options=csv.ReadOptions(block_size=8 * 1024**2),
                    parse_options=csv.ParseOptions(newlines_in_values=True),
                    convert_options=csv.ConvertOptions(
                        include_columns=fields, column_types=dict.fromkeys(fields, pa.string())
                    ),
                )
                for batch in reader:
                    grouped = pa.Table.from_batches([batch]).group_by(fields, use_threads=False)
                    for item in grouped.aggregate([([], "count_all")]).to_pylist():
                        code, label = (item[key] for key in fields)
                        if code not in EXPECTED and any(
                            word in label.upper() for word in ("GRANT", "COOPERATIVE AGREEMENT")
                        ):
                            raise ValueError(f"Unrecognized grant code {code} in {path.name}")
                        codes[code] += item["count_all"]
    if not codes:
        raise ValueError(f"No assistance rows in {path.name}")
    return dict(sorted(codes.items()))


def action_counts(db, file, receipt, codes):
    rows = db.execute(
        """
        SELECT assistance_type, count(*), count(*) FILTER (same_as_action)
        FROM read_parquet(?) GROUP BY assistance_type ORDER BY assistance_type
    """,
        [str(file)],
    ).fetchall()
    observed = {code: n for code, n, _ in rows}
    expected = {code: n for code, n in codes.items() if code in EXPECTED}
    if sum(codes.values()) != receipt["source_rows"] or observed != expected:
        raise ValueError(f"Scope differs from raw Treasury codes for {receipt['source']}")
    return {
        "source_rows": sum(codes.values()),
        "grant_actions": sum(observed.values()),
        "f001_f002": sum(observed.get(k, 0) for k in ("F001", "F002")),
        "shared_descriptions": sum(n for _, _, n in rows),
    }


def inventory(root, raw=None, recorded=None):
    manifests = {}
    all_parts = {}
    for stem in INPUTS:
        lock = sources.validate(json.loads((HERE / f"{stem}-v1.json").read_bytes()))
        manifests[stem] = sources.identity(lock)
        if all_parts.keys() & lock["sources"].keys():
            raise ValueError("Overlapping raw files")
        all_parts.update(lock["sources"])
    sources.validate({"format": 1, "sources": all_parts})
    coverage, hashes = {}, {}
    sizes, totals = Counter(), Counter()
    with catalog.connect() as db:
        for name, ref in sorted(all_parts.items()):
            _, scope = sources.identify(name)
            folder = extract.part(root / "cache", name, ref)
            receipt = extract.inspect(folder, name, ref, deep=True)
            hashes[name] = receipt["sha256"]
            sizes["raw_bytes"] += ref["bytes"]
            sizes["parquet_bytes"] += receipt["bytes"]
            if sources.relation(scope) == "actions":
                codes = census(raw / name, ref) if raw else recorded["codes"][name]
                metrics = action_counts(db, folder / "data.parquet", receipt, codes)
                totals.update(metrics)
                coverage[name] = codes
            elif receipt["source_rows"] != receipt["rows"]:
                raise ValueError(f"Unexpected filtering in {name}")
            else:
                totals[scope] += receipt["rows"]
    return {
        "releases": manifests,
        "projection": extract.recipe(),
        "partitions": len(hashes),
        "parquet_set_sha256": hashlib.sha256(
            json.dumps(hashes, sort_keys=True).encode()
        ).hexdigest(),
        **sizes,
        "counts": dict(totals),
        "codes": coverage,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--raw", type=Path, help="Recount Treasury codes directly in the ZIPs")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--record", type=Path)
    args = parser.parse_args()
    if args.record and not args.raw:
        parser.error("Recording an inventory requires the raw Treasury archives")
    record = json.loads((HERE / "inventory-v1.json").read_bytes()) if args.check else None
    result = inventory(args.root, args.raw, record)
    if record is not None and result != record:
        raise ValueError("Funding inventory changed")
    if args.record:
        save(args.record, (json.dumps(result, indent=2) + "\n").encode())
    print(result["partitions"], "files", result["parquet_bytes"], "bytes", result["counts"])


if __name__ == "__main__":
    main()
