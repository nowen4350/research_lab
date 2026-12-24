"""Frozen calendar and extraction rules for the daily queue experiment."""

import json
import tarfile
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import duckdb
from ct_sources import HERE, digest, read, require

AREAS = ("CISO", "ERCO", "MISO", "PJM", "SWPP")
GRID = HERE.parent / "delivery-frontier" / "grid-files.json"
START = {"train": date(2017, 8, 14), "test": date(2017, 11, 6)}
WEEKS = {"train": 11, "test": 4}
YEARS = {"train": (2023, 2024, 2025), "test": (2026,)}
JOB_SOURCE = {
    "url": "https://media.githubusercontent.com/media/msr-fiddle/philly-traces/29a1b87fa2d9ed80b83c9e3a37f3a88d382b031d/trace-data.tar.gz",
    "sha256": "2037ccf63a725a02be718b0e1aeee6142c90b7f62d0d849295120e9f6ba13d2c",
    "bytes": 1055988361,
}


def encode(obj):
    return (
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
    ).encode()


def checked(root, record):
    path = root / record["url"].split("/")[-1]
    require(
        path.stat().st_size == record["bytes"] and digest(path) == record["sha256"],
        "source mismatch",
    )
    return path


def gpu_seconds(job, submitted, cut):
    if job["status"] != "Pass":
        return "not_passed", 0
    if not job.get("attempts"):
        return "no_attempt", 0
    attempt = job["attempts"][-1]
    try:
        begin, end = (datetime.fromisoformat(attempt[k]) for k in ("start_time", "end_time"))
    except (KeyError, TypeError, ValueError):
        return "missing_time", 0
    if end >= cut:
        return "late", 0
    if begin < submitted or end <= begin:
        return "invalid_time", 0
    detail = attempt.get("detail")
    if not detail or any(not isinstance(d.get("gpus"), list) or not d["gpus"] for d in detail):
        return "missing_units", 0
    gpus = sum(len(d["gpus"]) for d in detail)
    seconds = int((end - begin).total_seconds())
    require(seconds > 0 and end - begin == timedelta(seconds=seconds), "nonsecond duration")
    return "used", seconds * gpus


def arrivals(rows, part):
    """Apply the submission filter before reading the final attempt."""
    begin = datetime.combine(START[part], datetime.min.time())
    stop = begin + timedelta(weeks=WEEKS[part])
    hours = [0] * (168 * WEEKS[part])
    counts = Counter()
    total = 0
    for job in rows:
        total += 1
        try:
            submitted = datetime.fromisoformat(job["submitted_time"])
        except (KeyError, TypeError, ValueError):
            counts["unreadable_submission_in_file"] += 1
            continue
        if not begin <= submitted < stop:
            continue
        key, work = gpu_seconds(job, submitted, stop + timedelta(days=7))
        counts[key] += 1
        hours[(submitted - begin) // timedelta(hours=1)] += work
    require(counts["used"] > 0, "no usable workload")
    return {"seconds": hours, "counts": dict(counts), "rows_in_file": total}


def jobs(root, part):
    path = checked(root, JOB_SOURCE)
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.isfile() and Path(member.name).name == "cluster_job_log":
                with archive.extractfile(member) as source:
                    rows = json.load(source)
                require(isinstance(rows, list), "expected a job array")
                return arrivals(rows, part)
    raise ValueError("job file missing")


def month(year):
    d = date(year, 3, 1)
    return datetime.combine(d + timedelta(days=(-d.weekday()) % 7), datetime.min.time())


def mwh(row):
    if not row:
        return 0
    number = Decimal(row)
    require(number.is_finite() and number == int(number), "noninteger reported MW")
    return max(0, int(number))


def power(root, part):
    """One observation per balancing authority per UTC hour, fixed Pacific clock."""
    files = read(GRID)["upstream"]
    result = {k: [] for k in AREAS}
    counts = Counter()
    with duckdb.connect(":memory:") as db:
        db.execute("set threads=2")
        for year in YEARS[part]:
            path = checked(root, files[f"EIA930_BALANCE_{year}_Jan_Jun.csv"])
            beg = month(year)
            suffix = " without Integrated Battery Storage" if year >= 2025 else ""
            solar = "Net Generation (MW) from Solar" + suffix + " (Adjusted)"
            wind = "Net Generation (MW) from Wind" + suffix + " (Adjusted)"
            rows = db.execute(
                f"""
                with src as (
                    select "Balancing Authority" as ba,
                        strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p')
                        - interval 9 hours as t,
                        "{wind}" as w, "{solar}" as s
                    from read_csv(?,header=true,all_varchar=true)
                )
                select ba,t,w,s from src where ba in (select unnest(?))
                    and t>=? and t<? order by ba,t
                """,
                [str(path), list(AREAS), beg, beg + timedelta(weeks=4)],
            ).fetchall()
            batch = {k: [] for k in AREAS}
            for area, t, w, s in rows:
                require(
                    t == beg + timedelta(hours=len(batch[area])), f"gap or duplicate for {area}"
                )
                for var, val in [("wind", w), ("solar", s)]:
                    if not val:
                        counts[area + "_" + var + "_missing"] += 1
                    elif Decimal(val) < 0:
                        counts[area + "_" + var + "_negative"] += 1
                batch[area].append([mwh(w), mwh(s)])
            for k in AREAS:
                require(len(batch[k]) == 4 * 168, f"incomplete {k}")
                result[k].extend(batch[k])
    return {"series": result, "counts": dict(counts)}


def inputs(root, grid, part):
    return {"part": part, "jobs": jobs(root, part), "power": power(grid, part)}
