"""Check primary passages and reconstruct the two difficulty levels with filmed tries."""

import hashlib
import logging
import xml.etree.ElementTree as ET
from collections import Counter

import duckdb

from data.evidence import anchors, archived, normalized


def trials(rows):
    """One row per recorded attempt, including repeat tries of one build."""
    seen = set()
    groups = {}
    for ident, attempt, verdict in rows:
        if not ident or (ident, attempt) in seen or verdict not in ("pass", "fail"):
            raise ValueError("Invalid or duplicate attempt")
        seen.add((ident, attempt))
        groups.setdefault(ident, []).append((attempt, int(verdict == "pass")))
    if not groups:
        raise ValueError("Empty comparison")
    return {k: [outcome for _, outcome in sorted(v)] for k, v in groups.items()}


def robot_counts(c):
    # Include only handed-in, physically scored benchmark Cross or Cross+Print
    # designs from levels 1 and 2. Use the released ID rather than video order.
    summary = c.execute("""select count(*),count(distinct sim_id),
        count(*) filter(where used_in='benchmark') from sims""").fetchone()
    if summary[0] != summary[1]:
        raise ValueError("Duplicate simulation ID")
    nrows = c.execute("select count(*) from videos").fetchone()[0]
    df = c.execute("""select d.sim_id, d.level, d.n_pieces, len(d.printed_parts),
          d.real_pass, s.crossed, d.crossed, d.robot_id=s.robot_id
        from designs d left join sims s on s.sim_id=d.sim_id
        where d.task in ('Cross','Cross+Print') and d.used_in='benchmark'
          and d.level in ('L1','L2') and d.real_pass is not null""").fetchall()
    matches = {r[0]: r for r in df}
    if len(matches) != len(df) or any(not all(r[5:]) for r in df):
        raise ValueError("Mismatch in the simulation link")
    rows = c.execute("""select paired_sim_id, "try", verdict from videos
        where used_in='benchmark' and paired_sim_id is not null""").fetchall()
    runs = trials(rows)
    if matches.keys() != runs.keys() or any(bool(max(runs[k])) != r[4] for k, r in matches.items()):
        raise ValueError("Physical outcomes do not match")
    result = {}
    for level in ("L1", "L2", "both"):
        keys = [k for k, r in matches.items() if r[1] == level or level == "both"]
        seq = [runs[k] for k in keys]
        if not seq or max(map(len, seq)) > 3:
            raise ValueError("Check the protocol")
        result[level] = dict(
            designs=len(keys),
            any_pass=sum(map(max, seq)),
            attempts=sum(map(len, seq)),
            successes=sum(map(sum, seq)),
            earliest=sum(s[0] for s in seq),
            three_attempts=sum(len(s) == 3 for s in seq),
            clean_three=sum(s == [1, 1, 1] for s in seq),
        )
    ids = set(k for k in matches if not any(runs[k]))
    loop = c.execute("""select original_sim_id,real_pass from designs
        where used_in='hardware_loop'""").fetchall()
    counted = Counter(v for k, v in loop if k in ids)
    if len({r[0] for r in loop}) != len(loop) or sum(counted.values()) != len(ids):
        raise ValueError("Ambiguous attempt to link redesigns")
    unpaired = c.execute("""select count(*) from videos
        where used_in='benchmark' and paired_sim_id is null""").fetchone()[0]
    # Clock proxy from Table 11. No printing charge, all extra parts available.
    times = [43 * r[2] + 1800 for r in df]
    result.update(
        simulations=summary[0],
        benchmark=summary[2],
        video_rows=nrows,
        unpaired=unpaired,
        recovered=counted[True],
        redesign_failed=counted[False],
        unknown=counted[None],
        extra_loop=len(loop) - len(ids),
        pieces=sum(r[2] for r in df),
        custom=sum(bool(r[3]) for r in df),
        bench_seconds=sum(times),
        max_tests=fit(times, 8 * 3600),
    )
    return result


def fit(durations, budget):
    if budget < 0 or not durations or min(durations) <= 0:
        raise ValueError("Need positive durations and a budget")
    for i, t in enumerate(sorted(durations)):
        if t > budget:
            return i
        budget -= t
    return len(durations)


def replay(root, ledger):
    d = root / ledger["version"]
    docs = ledger["documents"]
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    with duckdb.connect(":memory:") as c:
        for key, r in docs.items():
            path = d / key
            if r["format"] in ("pdf", "html"):
                anchors(archived(d, path.stem, r), r)
                continue
            if (
                path.stat().st_size != r["bytes"]
                or hashlib.sha256(path.read_bytes()).hexdigest() != r["sha256"]
            ):
                raise ValueError(f"Changed input {key}")
            if r["format"] == "parquet":
                table = c.read_parquet(str(path))
                table.create_view(r["view"])
                if any(x["column"] not in table.columns for x in r["checks"]):
                    raise ValueError(key)
            elif r["format"] == "xml":
                text = normalized("".join(ET.parse(path).find("body").itertext()))
                if any(normalized(x["text"]) not in text for x in r["checks"]):
                    raise ValueError(key)
            else:
                raise ValueError(key)
        result = robot_counts(c)
    print(
        len(docs),
        "digests,",
        sum(len(r["checks"]) for r in docs.values()),
        "source checks,",
        result["both"],
    )
    return result
