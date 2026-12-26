"""Verify the public calculations first. --data never downloads or changes inputs."""

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import audit_inputs
import bargain
import pilot_panel
import pilot_screen
import pv
import sensitivity
from openpyxl import load_workbook

from data.evidence import anchors

HERE = Path(__file__).parent
TIMES = ("202312", "202406", "202412", "202506", "202512")


def read(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def file_checks(root=None):
    files = read("files")["documents"]
    lock = read("lock")
    old = json.loads((HERE.parent / "reallocation/files.json").read_bytes())["documents"]
    tapes = {f"IMDB{t[2:]}.ZIP" for t in TIMES}
    reference = tapes | {"definitions.html"}
    require(len(files) == 34 and reference <= files.keys(), "incomplete source manifest")
    for path in reference:
        require(
            files[path]
            == {**old[path], "reused": "research/reallocation/files.json#/documents/" + path},
            "reused source discrepancy",
        )
    require(files["before.zip"]["sha256"] == lock["before_sha256"], "baseline digest")
    require(pilot_screen.sha(HERE / "protocol.md") == lock["plan_sha256"], "protocol edited")
    require(
        pilot_screen.sha(HERE / "pilot_screen.py") == lock["screen_sha256"], "frozen rule edited"
    )
    count = 0
    for name, r in files.items():
        require(
            Path(name).name == name
            and name.lower().endswith("." + r["format"])
            and re.fullmatch(r"[0-9a-f]{64}", r["sha256"])
            and r["bytes"] > 0
            and r["url"].startswith("https://"),
            "bad receipt",
        )
        if r["format"] in {"html", "pdf"}:
            require(r["checks"], "missing text checks")
            count += len(r["checks"])
        if root is None:
            continue
        path = root / name
        require(
            path.stat().st_size == r["bytes"] and pilot_screen.sha(path) == r["sha256"],
            "changed input " + name,
        )
        if r.get("checks"):
            anchors(path, r, compact=True)
        if name == "dgschema.xlsx":
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                sheet = book["Application Data Set Key"]
                for cell, want in r["cells"].items():
                    require(sheet[cell].value == want, "schema " + cell)
                require(
                    "kilowatts" in sheet["C16"].value and "PTO" in sheet["C28"].value,
                    "check units and date",
                )
            finally:
                book.close()
    require(count == 126, "source checks changed")
    if root is not None:
        print(f"{len(files)} digests, {count} passages, 11 columns, units and date", flush=True)


def portfolios(lock, record):
    markets = lock["markets"]
    require(len(markets) == 9 and len(record["peers"]) == 3, "market count")
    for pilot, others in record["peers"].items():
        require(
            len(others) == 2 and all(markets[c]["pilot"] == pilot for c in (pilot, *others)),
            "peer assignment",
        )
    link = record["revision_link"]
    for k in ["2022", "2025"]:
        result = record[k]
        rows = result["rows"]
        require(sum(rows.values()) == 2 * rows["rows"] + rows["footer"], "sample balance")
        require(
            0 < result["launch_month_excluded"] < result["in_windows"] <= rows["eligible"],
            "windows",
        )
        require(link["common"] + link["only_" + k] == result["in_windows"], "revision linkage")
        require(
            sensitivity.audit(result, record["peers"]) == result["exploration"],
            "weighting diagnostics",
        )


def quantities(data, stages):
    primary = pv.audit_stages(stages)
    require(all(data[k] == v for k, v in primary.items()), "physical stage arithmetic")
    extra = pv.variation(primary)
    extra["world_cells_minus_wafers_mw"] = {
        y: r["world"][1] - r["world"][0] for y, r in stages.items()
    }
    require(data["sensitivity"] == extra, "input sensitivity")
    require(set(data["imports"]) == set(TIMES), "tape list")
    for month, record in data["imports"].items():
        require(record["scanned"] >= record["relevant"] > 0, "empty border " + month)
        rows = record["reconciled"]
        require(set(rows) == {c.decode() for c in pv.CODES}, "commodity universe")
        for stage, prefix in pv.STAGES.items():
            a = record[stage]
            totals = [v for k, v in rows.items() if k.startswith(prefix.decode())]
            require(
                sum(v[1] for v in totals) == a["general_w"]
                and sum(v[3] for v in totals) == a["consumption_w"],
                "import flow",
            )
            require(
                0 <= a["china_w"] <= a["general_w"]
                and sum(a["top_three_w"].values()) <= a["general_w"],
                "origin totals",
            )
    require(
        pv.compare_imports(data["imports"], data["mirror"], stages["2025"]) == data["comparison"],
        "partner arithmetic",
    )


def accounts(root):
    data = pv.run(root, read("stages"))
    require(data == read("stages-result"), "stage and flow replay")
    for stamp, record in data["imports"].items():
        audit_inputs.tape(root / f"IMDB{stamp[2:]}.ZIP", stamp, record)
    return sum(r["scanned"] for r in data["imports"].values())


def panels(root):
    frame, lock = pilot_screen.prepare(root / "before.zip")
    require(lock == read("lock"), "private portfolio digest")
    dates = pilot_panel.places(frame)
    original = pilot_panel.read(root / "outcome.zip", dates)
    revision = pilot_panel.read(root / "revision.zip", dates, revised=True)
    actual = sensitivity.build(frame, original, revision)
    require(actual == read("pilot"), "pilot replay")
    return lock["raw_rows"]["rows"] + original.counts["rows"] + revision.counts["rows"]


def run(root=None):
    file_checks(root)
    lock, book = read("lock"), read("pilot")
    portfolios(lock, book)
    quantities(read("stages-result"), read("stages"))
    result = bargain.record()
    require(result == read("bargain"), "pricing games")
    print("Pricing enumerations", result["verification"])
    print(
        "Checked 3 decisions, 9 markets, 2 vintages, 5 import periods and 2 production years",
        flush=True,
    )
    if root is not None:
        with ProcessPoolExecutor(max_workers=2) as pool:
            flow = pool.submit(accounts, root)
            records = pool.submit(panels, root)
            audit_inputs.approvals(root, lock, book)
            print("Second parser and DuckDB matched 144 portfolios", flush=True)
            print(
                f"Matched the commitment and both follow-ups across {records.result():,} rows",
                flush=True,
            )
            print(f"Matched annual totals and fixed offsets on {flow.result():,} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    run(parser.parse_args().data)
