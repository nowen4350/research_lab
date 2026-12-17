"""Verified, create-only uploads to the private warehouse and its expiring scratch."""

import base64
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from .acquire import atomic, encode, hash_file
from .snapshot import connect, current, install, name, source, summary, validate, views

PREFIX = "pubmed/v1/"
LIMIT = 150_000_000_000
TIERS = (1, 7, 30)
SCRATCH = {days: f"{days}d/pubmed/scratch/" for days in TIERS}


def check_expiration(rules, days):
    """Require the expected, unconditional R2 rule for the whole scratch prefix."""
    if days not in SCRATCH:
        raise ValueError("Unknown scratch lifetime")
    target = SCRATCH[days]
    matches = []
    for rule in rules:
        if rule.get("Status") != "Enabled" or "Expiration" not in rule:
            continue
        filters = rule.get("Filter", {"Prefix": rule.get("Prefix", "")})
        prefix = filters.get("Prefix", filters.get("And", {}).get("Prefix", ""))
        if target.startswith(prefix) or prefix.startswith(target):
            matches.append((filters, rule["Expiration"]))
    if matches != [({"Prefix": f"{days}d/"}, {"Days": days})]:
        raise ValueError(f"Missing or conflicting {days}-day R2 expiration for {target}")


def check_capacity(inventory, added, limit):
    total = sum(size for size, _ in inventory.values()) + added
    if total > limit:
        raise ValueError(f"Would use {total} bytes for PubMed, above {limit} byte limit")
    return total


@dataclass(frozen=True)
class Object:
    path: str
    size: int
    md5: str

    @property
    def key(self):
        return PREFIX + self.path


def credentials(environ):
    fields = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
    missing = [field for field in fields if not environ.get(field)]
    if missing:
        raise ValueError("Missing environment settings: " + ", ".join(missing))
    if not re.fullmatch("[0-9a-f]{32}", environ["R2_ACCOUNT_ID"]):
        raise ValueError("Invalid R2_ACCOUNT_ID")
    if not re.fullmatch("[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", environ["R2_BUCKET"]):
        raise ValueError("Invalid R2_BUCKET")
    return {field: environ[field] for field in fields}


class R2:
    def __init__(self):
        self.values = credentials(os.environ)
        self.bucket = self.values["R2_BUCKET"]
        self.base = f"r2://{self.bucket}/{PREFIX}"
        account = self.values["R2_ACCOUNT_ID"]
        self.client = boto3.client(
            "s3",
            region_name="auto",
            endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
            aws_access_key_id=self.values["R2_ACCESS_KEY_ID"],
            aws_secret_access_key=self.values["R2_SECRET_ACCESS_KEY"],
            config=Config(
                signature_version="s3v4",
                connect_timeout=15,
                read_timeout=180,
                retries={"mode": "standard", "total_max_attempts": 5},
                s3={"addressing_style": "path"},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    def attach(self, db):
        db.execute("LOAD httpfs")
        scopes = [self.base, *(f"r2://{self.bucket}/{prefix}" for prefix in SCRATCH.values())]
        for key, field in (
            ("acct", "ACCOUNT_ID"),
            ("kid", "ACCESS_KEY_ID"),
            ("sec", "SECRET_ACCESS_KEY"),
        ):
            db.execute(f"SET VARIABLE {key} = ?", [self.values["R2_" + field]])
        try:
            db.execute(f"""CREATE TEMPORARY SECRET literature
                (TYPE r2, ACCOUNT_ID getvariable('acct'), KEY_ID getvariable('kid'),
                SECRET getvariable('sec'), SCOPE {scopes})""")
        finally:
            db.execute("RESET VARIABLE acct; RESET VARIABLE kid; RESET VARIABLE sec")

    def inventory(self):
        paginator = self.client.get_paginator("list_objects_v2")
        return {
            obj["Key"]: (obj["Size"], obj["ETag"].strip('"'))
            for prefix in ("pubmed/", *(f"{days}d/pubmed/" for days in TIERS))
            for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix)
            for obj in page.get("Contents", [])
        }

    def exists(self, path):
        """Only a missing object should trigger a cache miss."""
        try:
            head = self.client.head_object(Bucket=self.bucket, Key=PREFIX + path)
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise
        if head["ContentLength"] <= 0:
            raise ValueError(f"Empty R2 artifact {path}")
        return True

    def preserve(self, file, path, snapshot):
        """Create a versioned artifact under the durable private prefix."""
        if not re.fullmatch(
            r"(catalogs|derived)/[a-zA-Z0-9_-]+/[0-9a-f]{64}\.(duckdb|parquet)", path
        ):
            raise ValueError("Invalid artifact path")
        if path.split("/")[1] != snapshot:
            raise ValueError("Artifact belongs to another snapshot")
        rules = self.client.get_bucket_lifecycle_configuration(Bucket=self.bucket)
        for rule in rules["Rules"]:
            if rule.get("Status") != "Enabled" or "Expiration" not in rule:
                continue
            filters = rule.get("Filter", {"Prefix": rule.get("Prefix", "")})
            prefix = filters.get("Prefix", filters.get("And", {}).get("Prefix", ""))
            if (PREFIX + path).startswith(prefix):
                raise ValueError("An expiration rule covers the durable artifact")
        size = file.stat().st_size
        obj = Object(path, size, hash_file(file, "md5"))
        if required([obj], self.inventory(), LIMIT):
            with file.open("rb") as stream:
                self.put_verified(
                    obj.key,
                    stream,
                    size,
                    obj.md5,
                    Metadata={"pubmed-snapshot": snapshot, "sha256": hash_file(file)},
                )

    def put(self, root, obj):
        path = root / obj.path
        if path.stat().st_size != obj.size or hash_file(path, "md5") != obj.md5:
            raise ValueError(f"Local content changed: {obj.path}")
        with path.open("rb") as stream:
            self.put_verified(obj.key, stream, obj.size, obj.md5)

    def put_verified(self, key, stream, size, md5, **options):
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=stream,
                IfNoneMatch="*",
                ContentMD5=base64.b64encode(bytes.fromhex(md5)).decode(),
                **options,
            )
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
                raise
        head = self.client.head_object(Bucket=self.bucket, Key=key)
        if (head["ContentLength"], head["ETag"].strip('"')) != (size, md5):
            raise ValueError(f"R2 verification failed for {key}")
        return head

    def put_scratch(self, buffer, days, snapshot, *, run=None):
        rules = self.client.get_bucket_lifecycle_configuration(Bucket=self.bucket)
        check_expiration(rules["Rules"], days)
        size = buffer.getbuffer().nbytes
        check_capacity(self.inventory(), size, LIMIT)
        folder = f"{run.hex}/" if run is not None else ""
        key = SCRATCH[days] + folder + uuid4().hex + ".parquet"
        md5 = hashlib.md5(buffer.getbuffer()).hexdigest()
        buffer.seek(0)
        head = self.put_verified(
            key,
            buffer,
            size,
            md5,
            ContentType="application/vnd.apache.parquet",
            Metadata={"pubmed-snapshot": snapshot},
        )
        return f"r2://{self.bucket}/{key}", head.get("Expiration")

    def download(self, root, part):
        self.get_verified(
            PREFIX + part["path"],
            root / part["path"],
            part["size"],
            part["sha256"],
            reserve=5 * 1024**3,
        )

    def get_verified(self, key, path, size, sha256, *, reserve=0):
        """Reuse matching files. Expose a new file only after checking all bytes."""
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            if path.stat().st_size != size or hash_file(path) != sha256:
                raise ValueError(f"Local part conflict at {path}")
            return False
        if shutil.disk_usage(path.parent).free < size + reserve:
            raise OSError("Insufficient space to cache the next part")
        with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
            tmp = Path(scratch) / "part"
            obj = self.client.get_object(Bucket=self.bucket, Key=key)
            with obj["Body"] as stream, tmp.open("xb") as out:
                shutil.copyfileobj(stream, out, 1024 * 1024)
            if tmp.stat().st_size != size or hash_file(tmp) != sha256:
                raise ValueError(f"R2 download checksum failed for {path.name}")
            path.hardlink_to(tmp)
        return True

    def latest(self, scope, *, allow_empty=False):
        """Select by NLM file sequence, independent of listing order or upload time."""
        if scope not in ("full", "sample"):
            raise ValueError("Unknown snapshot scope")
        prefix = f"{PREFIX}snapshots/{scope}-"
        pages = self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix
        )
        candidates = {}
        pattern = re.compile(re.escape(prefix) + r"pubmed(\d{2})n(\d{4,})-[a-f0-9]{16}\.json")
        for page in pages:
            for obj in page.get("Contents", []):
                if match := pattern.fullmatch(obj["Key"]):
                    sequence = (int(match[1]), int(match[2]))
                    candidates.setdefault(sequence, set()).add(Path(obj["Key"]).stem)
        if not candidates:
            if allow_empty:
                return None
            raise ValueError(f"No published {scope} snapshot in R2")
        newest = candidates[max(candidates)]
        if len(newest) != 1:
            raise ValueError(
                f"Multiple publications for this update. Use --snapshot {sorted(newest)}"
            )
        return newest.pop()

    def manifest(self, key):
        if not re.fullmatch(r"(sample|full)-pubmed\d{2}n\d{4,}-[a-f0-9]{16}", key):
            raise ValueError("Invalid snapshot ID")
        data = self.client.get_object(Bucket=self.bucket, Key=f"{PREFIX}snapshots/{key}.json")
        with data["Body"] as body:
            manifest = json.loads(body.read())
        if name(manifest) != key:
            raise ValueError("Remote manifest identity mismatch")
        validate(manifest["sources"], manifest["scope"] == "sample")
        if (
            manifest["schema"] != 1
            or not manifest["parts"]
            or not all(
                re.fullmatch(r"[a-f0-9]{64}", p["sha256"])
                and p["path"] == f"parts/{p['sha256']}.parquet"
                for p in manifest["parts"]
            )
        ):
            raise ValueError("Invalid Parquet path in manifest")
        return manifest


def raw_objects(rows):
    return [Object("raw/" + source(r).path, r["size"], r["md5"]) for r in rows]


def snapshot_objects(manifest):
    parts = [Object(p["path"], p["size"], p["md5"]) for p in manifest["parts"]]
    return raw_objects(manifest["sources"]) + parts


def required(objects, inventory, limit):
    todo = []
    seen = set()
    for obj in objects:
        if obj.key in seen or obj.size <= 0 or obj.size > 5 * 1024**3:
            raise ValueError(f"Invalid upload: {obj.path}")
        seen.add(obj.key)
        if obj.key not in inventory:
            todo.append(obj)
        elif inventory[obj.key] != (obj.size, obj.md5):
            raise ValueError(f"Existing R2 object differs: {obj.path}. Refusing to overwrite.")
    total = check_capacity(inventory, sum(o.size for o in todo), limit)
    print(
        f"R2 preflight: {len(todo)} new, {len(objects) - len(todo)} reused, "
        f"{total} bytes including previous snapshots and scratch",
        flush=True,
    )
    return todo


def transfer(store, root, todo, workers):
    start = time.monotonic()
    total = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, obj in enumerate(pool.map(lambda item: upload(store, root, item), todo), 1):
            total += obj.size
            if i % 10 == 0 or i == len(todo):
                print(
                    f"Verified {i}/{len(todo)}, {total} bytes in {time.monotonic() - start:.1f}s",
                    flush=True,
                )


def upload(store, root, obj):
    store.put(root, obj)
    return obj


def verify_remote(store, root, manifest):
    with connect(root) as db:
        store.attach(db)
        views(db, store.base, manifest["parts"])
        expected = manifest["stats"]
        if manifest["scope"] == "sample":
            if summary(db) != expected:
                raise ValueError("Remote sample differs from local")
        else:
            result = db.execute("""SELECT count(*), bit_xor(hash(pmid, event_id))
                                    FROM articles""").fetchall()[0]
            if result != (expected["articles"], expected["event_hash"]):
                raise ValueError("Remote live article count or fingerprint differs")
    print("Verified remote PMID and event fingerprint", flush=True)


def publish(root, scope, store, workers=3):
    manifest = current(root, scope)
    if not manifest:
        raise ValueError("Build a local snapshot before publication")
    publish_snapshot(root, manifest, store, workers)
    atomic(root / f"{scope}.published", (name(manifest) + "\n").encode())


def check_parent(store, manifest):
    """Avoid a fork if a retained local cache lags the published R2 sequence."""
    latest = store.latest(manifest["scope"], allow_empty=True)
    if latest in (manifest["parent"], name(manifest)):
        return
    # A fresh, explicitly built annual baseline can start a new sequence.
    year = source(manifest["sources"][0]).epoch
    if not manifest["parent"] and latest and latest.split("-")[1][6:8] < year:
        return
    raise ValueError("Published parent advanced. Retry 'warehouse refresh' without --root.")


def publish_snapshot(root, manifest, store, workers, *, remote_parent=False):
    if manifest.get("synthetic"):
        raise ValueError("Synthetic examples are local only")
    key = name(manifest)
    path = f"snapshots/{key}.json"
    if remote_parent:
        atomic(root / path, encode(manifest))
    commit = Object(path, (root / path).stat().st_size, hash_file(root / path, "md5"))
    todo = required([*snapshot_objects(manifest), commit], store.inventory(), LIMIT)
    if todo:
        if commit in todo:
            check_parent(store, manifest)
        transfer(store, root, [o for o in todo if o != commit], workers)
        verify_remote(store, None if remote_parent else root, manifest)
        if commit in todo:
            check_parent(store, manifest)
            store.put(root, commit)
    if store.manifest(key) != manifest:
        raise ValueError("R2 manifest differs from local snapshot")
    print(f"Verified {store.base}{path}", flush=True)


def restore(root, key, store, workers):
    manifest = store.manifest(key)
    scope = manifest["scope"]
    prior = current(root, scope)
    if prior and name(prior) != key:
        raise ValueError("Choose a fresh root to restore a different snapshot")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, _ in enumerate(pool.map(lambda p: store.download(root, p), manifest["parts"]), 1):
            if i % 10 == 0 or i == len(manifest["parts"]):
                print(f"Restored {i}/{len(manifest['parts'])} parts", flush=True)
    with connect(root) as db:
        views(db, f"{root}/", manifest["parts"])
        if summary(db) != manifest["stats"]:
            raise ValueError("Local restore disagrees with R2 manifest")
    install(root, manifest)
    atomic(root / f"{scope}-sources.json", encode(manifest["sources"]))
    atomic(root / f"{scope}.published", (key + "\n").encode())


def safe_error(exc):
    if isinstance(exc, ClientError):
        return f"R2 {exc.operation_name} HTTP {exc.response['ResponseMetadata']['HTTPStatusCode']}"
    if isinstance(exc, BotoCoreError):
        return f"R2 transport failed ({type(exc).__name__})"
    return re.sub(r"[a-f0-9]{32}\.r2\.cloudflarestorage\.com", "R2", str(exc))
