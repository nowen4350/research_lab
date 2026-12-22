"""Run the correspondence screen against private inputs without a persistent database."""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

HERE = Path(__file__).resolve().parent
RELEASE = "efecb10f7c3cd28b7293290a2b732e977c80a6e5d43a447a8ef65087279e3b00"


def screen(db):
    result = db.execute((HERE / "correspondence.sql").read_text())
    names = [c[0] for c in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def run(root, catalog, memory, addresses=False):
    lock = json.loads((catalog / "trademarks-v1.json").read_bytes())
    parts = json.loads((catalog / "trademark-parts.json").read_bytes())
    from data.collections import cache, release

    if release.identity(lock) != RELEASE:
        raise ValueError("Unexpected trademark release")
    settings = {"threads": 2, "memory_limit": "5GB", "max_temp_directory_size": "0B"}
    with TemporaryDirectory(dir=memory) as tmp, duckdb.connect(config=settings) as db:
        path = cache.database(root, lock)
        db.execute("ATTACH '" + str(path).replace("'", "''") + "' AS base (READ_ONLY)")
        for name, key in (("case_file", "marks"), ("correspondent", "classes")):
            member = f"data/{name}/data_0.parquet"
            part = Path(tmp) / (name + ".parquet")
            archive = root / (lock["sources"][key]["sha256"] + ".zip")
            with ZipFile(archive) as z, z.open(member) as src, part.open("wb") as dst:
                shutil.copyfileobj(src, dst, 4 << 20)
            with part.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != parts[member]["sha256"]:
                    raise ValueError("Unexpected shard")
            db.read_parquet(str(part)).create_view("raw_" + name)
        results = screen(db)
        if not addresses:
            return results
        if results != json.loads((HERE / "correspondence.json").read_bytes()):
            raise ValueError("Unexpected totals")
        return db.execute("""
            SELECT address_line, zip5, applicant_names, cases, chip_cases, target
            FROM offices WHERE screen='broad' AND zip5 IS NOT NULL AND applicant_names>=10
            ORDER BY applicant_names DESC, cases DESC, zip5, address_line
        """).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--memory", type=Path, default=Path("/dev/shm"))
    parser.add_argument(
        "--private-addresses",
        action="store_true",
        help="Emit shared street/ZIP rows to a private redirected file",
    )
    args = parser.parse_args()
    if args.private_addresses and sys.stdout.isatty():
        parser.error("Redirect the private output under .local/")
    sys.path.insert(0, str(Path.cwd()))
    print(
        json.dumps(
            run(args.cache, Path("data/collections"), args.memory, args.private_addresses), indent=2
        )
    )
