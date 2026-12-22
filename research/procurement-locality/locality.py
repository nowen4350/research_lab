"""Compare recipient and performance geography with a shuffle inside purchase groups."""

import argparse
import json
import math
import random
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import fmean, median
from zipfile import ZipFile

import duckdb

SEED = 20261222

# The reference archive covers Defense awards. Keep actions funded outside code 097.
# Identifiers stay in memory and never reach the output.
ACTIONS = """
SELECT contract_award_unique_key, action_date, contract_transaction_unique_key,
    CAST(CAST(federal_action_obligation AS DECIMAL(24,2)) * 100 AS BIGINT),
    funding_agency_code || ':' || product_or_service_code,
    recipient_uei, recipient_country_code, primary_place_of_performance_country_code,
    recipient_state_code, primary_place_of_performance_state_code,
    nullif(regexp_extract(recipient_zip_4_code, '^[0-9]{5}'), ''),
    nullif(regexp_extract(primary_place_of_performance_zip_4, '^[0-9]{5}'), '')
FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='"', escape='"',
    max_line_size=8000000)
WHERE funding_agency_code <> '097'
"""


def read_member(archive, member):
    command = ["unzip", "-p", archive, member]
    with (
        subprocess.Popen(command, stdout=subprocess.PIPE) as source,
        duckdb.connect(config={"threads": 1}) as db,
    ):
        rows = db.execute(ACTIONS, [f"/dev/fd/{source.stdout.fileno()}"]).fetchall()
    if source.returncode:
        raise ValueError(f"unzip failed for {member}")
    return rows


def read_archive(archive):
    members = [name for name in ZipFile(archive).namelist() if name.endswith(".csv")]
    if not members:
        raise ValueError("No CSV members")
    with ThreadPoolExecutor(min(5, len(members))) as pool:
        parts = pool.map(lambda member: read_member(archive, member), members)
        return [row for part in parts for row in part]


def collapse(actions):
    """Net each award and take its geography from the latest action."""
    grouped = defaultdict(list)
    for row in actions:
        grouped[row[0]].append(row)
    counts = Counter(actions=len(actions), awards=len(grouped))
    awards = []
    for key in sorted(grouped):
        rows = grouped[key]
        if sum(row[3] or 0 for row in rows) <= 0:
            counts["nonpositive"] += 1
            continue
        last = max(rows, key=lambda row: row[1:3])
        if last[6:8] != ("USA", "USA"):
            counts["not_domestic"] += 1
            continue
        awards.append((last[4] or "unknown", last[5], *last[8:]))
    return awards, dict(counts)


def kilometers(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1, h)))


def shuffled(groups, values, rng):
    """Permute values without moving any value to another group."""
    result = list(values)
    for index in groups:
        picked = [values[i] for i in index]
        rng.shuffle(picked)
        for i, value in zip(index, picked, strict=True):
            result[i] = value
    return result


def compare(rows, statistic, repeats, larger=True):
    """Score (group, recipient, performance) rows. The p value is one-sided for locality."""
    members = defaultdict(list)
    for row in rows:
        members[row[0]].append(row)
    # A shuffle cannot change a group with one row.
    rows = [row for group in members.values() if len(group) > 1 for row in group]
    if not rows:
        return None
    index = defaultdict(list)
    for i, row in enumerate(rows):
        index[row[0]].append(i)
    a, b = [row[1] for row in rows], [row[2] for row in rows]
    rng = random.Random(SEED)
    observed = statistic(a, b)
    null = sorted(statistic(a, shuffled(index.values(), b, rng)) for _ in range(repeats))
    beyond = sum(x >= observed if larger else x <= observed for x in null)
    edge = round(0.025 * (repeats - 1))
    return {
        "rows": len(rows),
        "groups": len(index),
        "observed": round(observed, 4),
        "null_mean": round(fmean(null), 4),
        "null_95": [round(null[edge], 4), round(null[-1 - edge], 4)],
        "p": round((1 + beyond) / (repeats + 1), 4),
    }


def score(awards, points, repeats=199, pooled=False):
    """Awards hold group, recipient, both states and both ZIP codes."""
    if not awards:
        raise ValueError("No awards to compare")
    distances = {}

    def share(a, b):
        return sum(x == y for x, y in zip(a, b, strict=True)) / len(a)

    def distance(a, b):
        for pair in zip(a, b, strict=True):
            if pair not in distances:
                distances[pair] = kilometers(points[pair[0]], points[pair[1]])
        return median(distances[pair] for pair in zip(a, b, strict=True))

    group = [("all" if pooled else row[0]) for row in awards]
    states = [(g, r[2], r[3]) for g, r in zip(group, awards, strict=True) if r[2] and r[3]]
    zips = [(g, r[4], r[5]) for g, r in zip(group, awards, strict=True) if r[4] and r[5]]
    mapped = [row for row in zips if row[1] in points and row[2] in points]
    return {
        "rows": len(awards),
        "missing_state": len(awards) - len(states),
        "missing_zip": len(awards) - len(zips),
        "unmapped_zip": len(zips) - len(mapped),
        "same_state": compare(states, share, repeats),
        "same_zip": compare(zips, share, repeats),
        "median_km": compare(mapped, distance, repeats, larger=False),
    }


def synthetic(local, awards=1200):
    """Invent six states in two regions with one purchase group per region.

    `local` is the chance that work happens at the recipient's ZIP code beyond the
    regional pattern of the purchase group.
    """
    rng = random.Random(SEED)
    points = {
        f"{s}{z:04}": (35 + s % 3 * 3 + z / 10, (-120 if s < 3 else -80) + z / 10)
        for s in range(6)
        for z in range(10)
    }
    names = list(points)
    rows = []
    for i in range(awards):
        region = names[30 * (i % 2) :][:30]
        r, p = rng.choice(region), rng.choice(region)
        if rng.random() < local:
            p = r
        # Known gaps exercise the reported denominators.
        state = None if i % 100 == 0 else r[0]
        rows.append((f"group-{i % 2}", str(i), state, p[0], r, None if i % 50 == 0 else p))
    return rows, points


def demo():
    result = {}
    for name, local in (("no_added_locality", 0), ("added_locality", 0.2)):
        rows, points = synthetic(local)
        result[name] = {
            "within_group": score(rows, points),
            "pooled": score(rows, points, pooled=True),
        }
    return result


def real(archive, census):
    awards, counts = collapse(read_archive(archive))
    with duckdb.connect(census, read_only=True) as db:
        db.execute("CREATE TEMP VIEW places AS SELECT zcta, latitude, longitude FROM points")
        points = {z: (lat, lon) for z, lat, lon in db.execute("FROM places").fetchall()}
    # Repeat awards to one recipient are dependent, so also count each distinct link once.
    return {
        "counts": counts,
        "awards": score(awards, points),
        "distinct_links": score(sorted(set(awards), key=str), points),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", help="local USAspending contracts ZIP")
    parser.add_argument("--census", help="local us-v1 DuckDB file with the points table")
    args = parser.parse_args()
    if bool(args.archive) != bool(args.census):
        parser.error("--archive and --census go together")
    result = real(args.archive, args.census) if args.archive else demo()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
