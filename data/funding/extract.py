"""Stream ZIP members through Arrow into reusable versioned local Parquet."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

from data.funding import sources

ACTIONS = {
    "assistance_transaction_unique_key": "transaction_id",
    "assistance_award_unique_key": "award_id",
    "award_id_fain": "fain",
    "action_date_fiscal_year": "fy",
    "action_date": "action_date",
    "action_type_code": "action_type",
    "assistance_type_code": "assistance_type",
    "awarding_agency_code": "agency",
    "awarding_sub_agency_code": "subagency",
    "funding_agency_code": "funding_agency",
    "recipient_uei": "recipient_uei",
    "cfda_number": "program",
    "federal_action_obligation": "obligation",
    "transaction_description": "description",
    "prime_award_base_transaction_description": "base_description",
}
PROJECTS = {
    "APPLICATION_ID": "application_id",
    "ACTIVITY": "activity",
    "APPLICATION_TYPE": "application_type",
    "CORE_PROJECT_NUM": "project",
    "FY": "fy",
    "SUBPROJECT_ID": "subproject",
    "TOTAL_COST": "total_cost",
    "PROJECT_TITLE": "title",
}
LINKS = {"PMID": "pmid", "PROJECT_NUMBER": "project"}
COLUMNS = {"actions": ACTIONS, "projects": PROJECTS, "links": LINKS}
TYPES = {
    "pmid": pa.int64(),
    "fy": pa.int16(),
    "obligation": pa.decimal128(20, 2),
    "total_cost": pa.decimal128(20, 2),
    "action_date": pa.date32(),
}
# Historical derivatives can be read only by explicit digest. Builds always use
# this checkout's code. Provider revisions also affect earlier fiscal years.
GRANTS = pa.array(["02", "03", "04", "05", "F001", "F002"])
ACTION_VIEW = """
    * EXCLUDE (other_base, same_as_action),
    CASE WHEN same_as_action THEN description ELSE other_base END AS base_description
"""


def share_text(batch):
    """Preserve both original nulls. Store repeated non-null descriptions only once."""
    base = batch["base_description"]
    same = pc.fill_null(pc.equal(batch["description"], base), False)
    other = pc.if_else(same, pa.scalar(None, pa.string()), base)
    index = batch.schema.get_field_index("base_description")
    return batch.set_column(index, "other_base", other).append_column("same_as_action", same)


def recipe():
    parts = [
        Path(__file__).read_bytes(),
        Path(sources.__file__).read_bytes(),
        pa.__version__.encode(),
    ]
    return hashlib.sha256(b"\0".join(parts)).hexdigest()


def batches(stream, year, scope):
    names = COLUMNS[sources.relation(scope)]
    reader = csv.open_csv(
        stream,
        read_options=csv.ReadOptions(block_size=8 * 1024**2),
        parse_options=csv.ParseOptions(newlines_in_values=True),
        convert_options=csv.ConvertOptions(
            include_columns=list(names),
            column_types={key: TYPES.get(col, pa.string()) for key, col in names.items()},
            null_values=[""],
            strings_can_be_null=True,
        ),
    )
    for batch in reader:
        n = batch.num_rows
        batch = batch.rename_columns(list(names.values()))
        if "fy" in batch.schema.names and (
            batch["fy"].null_count or not pc.all(pc.equal(batch["fy"], year)).as_py()
        ):
            raise ValueError(f"Unexpected fiscal year in {year} {scope}")
        if names is ACTIONS:
            if scope != "All" and (
                batch["agency"].null_count or not pc.all(pc.equal(batch["agency"], scope)).as_py()
            ):
                raise ValueError(f"Unexpected agency in {year} {scope}")
            batch = share_text(batch.filter(pc.is_in(batch["assistance_type"], value_set=GRANTS)))
        if names is LINKS:
            batch = batch.append_column("link_file_year", pa.repeat(pa.scalar(year, pa.int16()), n))
        yield n, batch


def convert(source, target):
    year, scope = sources.identify(source.name)
    counts = {"rows": 0, "source_rows": 0}
    pending = []
    size = 0
    with sources.members(source) as archive:
        names = COLUMNS[sources.relation(scope)]
        schema = pa.schema([(col, TYPES.get(col, pa.string())) for col in names.values()])
        if names is ACTIONS:
            schema = share_text(schema.empty_table().combine_chunks()).schema
        if names is LINKS:
            schema = schema.append(pa.field("link_file_year", pa.int16()))
        with pq.ParquetWriter(
            target, schema, compression="zstd", compression_level=5, write_page_checksum=True
        ) as writer:
            for part in archive.namelist():
                with archive.open(part) as stream:
                    for n, batch in batches(stream, year, scope):
                        counts["source_rows"] += n
                        if not batch.num_rows:
                            continue
                        counts["rows"] += batch.num_rows
                        pending.append(batch)
                        size += batch.nbytes
                        if size >= 64 * 1024**2 or len(pending) >= 64:
                            writer.write_table(
                                pa.Table.from_batches(pending), row_group_size=131072
                            )
                            pending.clear()
                            size = 0
            if pending:
                writer.write_table(pa.Table.from_batches(pending), row_group_size=131072)
    if not counts["source_rows"]:
        raise ValueError(f"Empty input {source.name}")
    return counts


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def part(cache, name, ref, *, projection=None):
    """The filename matters too. The link-file year is derived from it."""
    key = recipe() if projection is None else projection
    if projection is not None and (len(key) != 64 or any(c not in "0123456789abcdef" for c in key)):
        raise ValueError("Expected an explicit projection SHA-256")
    return cache / key / ref["sha256"] / name.removesuffix(".zip")


def inspect(folder, name, ref, *, deep=False, projection=None):
    path = folder / "data.parquet"
    record = json.loads((folder / "receipt.json").read_bytes())
    if (
        record["source"] != name
        or record["input"] != ref
        or record["recipe"] != (recipe() if projection is None else projection)
        or record["bytes"] != path.stat().st_size
        or record["rows"] != pq.read_metadata(path).num_rows
        or not 0 <= record["rows"] <= record["source_rows"]
        or not record["source_rows"]
        or (deep and record["sha256"] != digest(path))
    ):
        raise ValueError(f"Inconsistent cached data for {name}")
    return record


def build(raw, cache, name, ref):
    folder = part(cache, name, ref)
    if not folder.exists():
        source = raw / name
        sources.checked(source, ref)
        folder.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with TemporaryDirectory(dir=folder.parent) as directory:
            stage = Path(directory)
            path = stage / "data.parquet"
            counts = convert(source, path)
            record = {
                "source": name,
                "input": ref,
                "recipe": recipe(),
                "bytes": path.stat().st_size,
                "sha256": digest(path),
                **counts,
            }
            (stage / "receipt.json").write_text(json.dumps(record, sort_keys=True) + "\n")
            inspect(stage, name, ref)
            stage.rename(folder)
    return inspect(folder, name, ref, deep=True)


def paths(lock, cache, *, deep=False, projection=None):
    result = {}
    for name, ref in sources.validate(lock)["sources"].items():
        folder = part(cache, name, ref, projection=projection)
        inspect(folder, name, ref, deep=deep, projection=projection)
        table = sources.relation(sources.identify(name)[1])
        result.setdefault(table, []).append(str(folder / "data.parquet"))
    return result


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--build", type=Path, help="Source directory for missing partitions")
    args = parser.parse_args()
    lock = sources.validate(json.loads(args.manifest.read_bytes()))
    for name, ref in lock["sources"].items():
        if args.build:
            record = build(args.build, args.cache, name, ref)
        else:
            record = inspect(part(args.cache, name, ref), name, ref, deep=True)
        print(name, record["source_rows"], record["rows"], record["bytes"], flush=True)


if __name__ == "__main__":
    main()
