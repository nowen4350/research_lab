"""Compare two fixed Taiwan snapshots and preserve distinct event definitions."""

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from data.evidence import anchors, archived, read
from research.leverage.forecasts import QUESTIONS, bp

HERE = Path(__file__).resolve().parent
RECORD = HERE / "frontierodds.json"
SOURCES = HERE / "frontierodds-files.json"
PREVIOUS = HERE / "forecasts.json"
MANIFOLD = {"marlon": "attempt", "victory": "wire", "year30": None, "year35": None}
MARKETS = {"poly": "offensive", "block": "blockade"}
SCREENS = {"nano": ["nano"], "labor": ["survey"], "biped": ["leap", "robot"]}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(record, ledger):
    docs = ledger["documents"]
    expected = (
        set(MANIFOLD)
        | set(MARKETS)
        | {
            "metag",
            "metae",
            "deaths",
            "deathse",
            "swift",
            "agent",
            "survey",
            "leap",
            "nano",
            "robot",
        }
    )
    day = record["as_of"]
    require(day == ledger["as_of"] == "2026-12-27", "Snapshot date")
    require(ledger["directory"] == "frontierodds/v1" and docs.keys() == expected, "Sources")
    fetched = {}
    for key, doc in docs.items():
        t = datetime.fromisoformat(doc["retrieved"])
        require(
            t.date().isoformat() == day
            and t.tzinfo == UTC
            and doc["url"].startswith("https://")
            and doc["checks"]
            and doc["bytes"] > 0
            and re.fullmatch("[0-9a-f]{64}", doc["sha256"]),
            f"Source metadata for {key}",
        )
        fetched[key] = t
    prior = read(PREVIOUS)
    require(len(record["crowd"]) == len(QUESTIONS), "Missing horizon")
    for row, (year, qid) in zip(record["crowd"], QUESTIONS.items(), strict=True):
        old = prior["before_january"][year]
        prev = old["latest"]
        require(
            row["id"] == qid == old["id"]
            and row["event"] == "main"
            and row["source"] == "metae"
            and row["rules"] == "metag"
            and row["before"] == f"{year}-01-01T05:00:00Z"
            and datetime.fromisoformat(prev["utc"])
            < datetime.fromisoformat(row["at"])
            <= fetched["metae"]
            and row["n"] > 0,
            "Crowd event, horizon or date",
        )
        require((bp(row["p"]) - prev["center_bp"]) / 100 == row["change_pp"], "Crowd change")

    for group, events in (("manifold", MANIFOLD), ("polymarket", MARKETS)):
        rows = record[group]
        require(len(rows) == len(events) and {r["source"] for r in rows} == events.keys(), group)
        for row in rows:
            key = row["source"]
            require(row["event"] == events[key], "Market definition")
            if group == "manifold":
                stamp = fetched[key].timestamp() * 1000
                require(
                    0 < row["last_bet_ms"] <= stamp < row["close_ms"]
                    and 0 <= row["level"] <= 1
                    and row["bettors"] > 0,
                    "Manifold price or date",
                )
                continue
            old = prior["separate_markets"][key]
            bid, ask = bp(row["bid"]), bp(row["ask"])
            require(
                row["id"] == old["id"]
                and bid <= ask
                and datetime.fromisoformat(old["updated"])
                < datetime.fromisoformat(row["updated"])
                <= fetched[key]
                and (bid + ask - 2 * old["mid_bp"]) / 200 == row["change_mid_cents"],
                "Quote or midpoint change",
            )
    conflict = record["conflict"]
    require(
        conflict["event"] == "fatal"
        and conflict["source"] == "deaths"
        and conflict["embed"] == "deathse"
        and conflict["before_year"] == 2050
        and conflict["id"] == 7512
        and conflict["p"] == 0.70
        and conflict["n"] > 0
        and datetime.fromisoformat(conflict["at"]) <= fetched["deathse"],
        "Conflict horizon",
    )
    proposed = record["taiwan_candidates"]
    require(
        proposed["year_ends_et"] == [2027, 2030, 2035]
        and proposed["events"] == ["main", "blockade", "fatal"]
        and proposed["comparable_crowd_ids"]
        == {"main": [34363, None, None], "blockade": [None] * 3, "fatal": [None] * 3},
        "Mismatched Taiwan horizon",
    )
    require(
        record["model"] == dict(source="agent", event="offensive", requested=day, p=0.04, draws=1),
        "Agent scan",
    )
    panel = record["panel"]
    require(
        panel
        == dict(
            source="swift",
            event="swift",
            published="2025-11-28",
            p=0.09,
            forecaster_range=[0.049, 0.15],
        ),
        "Blockade panel",
    )
    require(
        record["survey"]
        == dict(
            source="survey", event="faol", wave=2023, n=774, cdf_by_year={"2037": 0.1, "2116": 0.5}
        ),
        "Survey horizons",
    )
    require(
        record["candidate_year_ends_utc"] == [2030, 2035]
        and record["comparable_probabilities"] == dict.fromkeys(SCREENS)
        and record["candidates"].keys() == SCREENS.keys(),
        "Unsupported target estimate",
    )
    robot = record["robot_panel"]
    require(
        robot["source"] == "leap"
        and robot["expert_median_year"] == 2034
        and robot["superforecaster_median_year"] == 2032
        and robot["public_median_year"] == 2039,
        "Robot task medians",
    )
    for key, sources in SCREENS.items():
        obj = record["candidates"][key]
        require(obj["screen"] == sources and obj["definition"].strip(), "Candidate coverage")
    require(
        record["rules"].keys()
        == {"main", "attempt", "wire", "offensive", "blockade", "fatal", "swift", "faol"}
        and all(record["rules"].values()),
        "Missing rules",
    )
    require(
        len({m["id"] for m in record["manifold"]}) == len(MANIFOLD),
        "Duplicate Manifold market",
    )
    return [r["change_pp"] for r in record["crowd"]]


def latest(path, qid):
    """A single-question page may also contain a post object with the same ID."""
    html = path.read_text().replace('\\"', '"')
    matches = []
    for hit in re.finditer(r'\{"id":' + str(qid) + ",", html):
        try:
            obj = json.JSONDecoder().raw_decode(html, hit.start())[0]
        except json.JSONDecodeError:
            continue
        if "aggregations" in obj:
            matches.append(obj)
    require(len(matches) == 1, f"Expected one embedded question {qid}")
    question = matches[0]
    require(question["status"] == "open", "Closed question")
    return question, question["aggregations"]["recency_weighted"]["latest"]


def compare_point(point, row):
    require(
        point["centers"] == [row["p"]]
        and point["forecaster_count"] == row["n"]
        and datetime.fromtimestamp(point["start_time"], UTC) == datetime.fromisoformat(row["at"]),
        "Crowd snapshot",
    )


def verify(root, record, ledger):
    paths = {}
    for key, doc in ledger["documents"].items():
        path = archived(root / ledger["directory"], key, doc)
        anchors(path, doc)
        paths[key] = path
    group = read(paths["metag"])
    require(group["id"] == 11480, "Invasion post")
    refs = {q["id"]: q for q in group["group_of_questions"]["questions"]}
    for row in record["crowd"]:
        q, point = latest(paths["metae"], row["id"])
        for item in (q, refs[row["id"]]):
            require(
                item["scheduled_close_time"] == row["before"]
                and item["post_id"] == 11480
                and item["default_aggregation_method"] == "recency_weighted",
                "Invasion rule",
            )
        compare_point(point, row)
    conflict = record["conflict"]
    require(read(paths["deaths"])["question"]["id"] == conflict["id"], "Conflict ID")
    q, point = latest(paths["deathse"], conflict["id"])
    require(q["scheduled_close_time"] == "2050-01-01T04:00:00Z", "Conflict close")
    compare_point(point, conflict)
    require(len(read(paths["nano"])) == 12 and len(read(paths["robot"])) == 7, "Search coverage")
    for row in record["manifold"]:
        m = read(paths[row["source"]])
        require(
            not m["isResolved"]
            and m["id"] == row["id"]
            and m["question"] == row["title"]
            and m["probability"] == row["level"]
            and m["uniqueBettorCount"] == row["bettors"]
            and m["lastBetTime"] == row["last_bet_ms"]
            and m["closeTime"] == row["close_ms"],
            "Manifold snapshot",
        )
    for row in record["polymarket"]:
        markets = read(paths[row["source"]])["markets"]
        (m,) = [x for x in markets if x["id"] == row["id"]]
        require(
            m["active"]
            and not m["closed"]
            and m["endDate"] == "2028-01-01T04:59:00Z"
            and json.loads(m["outcomes"]) == ["Yes", "No"]
            and m["updatedAt"] == row["updated"]
            and m["bestBid"] == row["bid"]
            and m["bestAsk"] == row["ask"],
            "Polymarket snapshot",
        )
    return sum(len(doc["checks"]) for doc in ledger["documents"].values())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, help="Private archive root, e.g. .local")
    args = cli.parse_args()
    record, ledger = read(RECORD), read(SOURCES)
    changes = check(record, ledger)
    print(
        f"3 crowd changes (pp) {changes}, 6 markets, 1 conflict center, "
        "1 model, 3 panels, 3 unmatched targets"
    )
    if args.root:
        count = verify(args.root, record, ledger)
        print(f"{len(ledger['documents'])} files, {count} anchors, 10 market/crowd rows")


if __name__ == "__main__":
    main()
