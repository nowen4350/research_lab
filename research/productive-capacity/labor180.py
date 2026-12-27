"""Replay the labor study from Git or compare all results with the archived inputs."""

import argparse
from pathlib import Path
from zipfile import ZipFile

import bottleneck_data as data
import emergency
import mobility

from data.evidence import read

HERE = Path(__file__).resolve().parent
SAVED = HERE / "labor180.json"
DOCUMENTS = (
    "onet.zip",
    "soc.html",
    "j2j.gz",
    "cps22-guide.pdf",
    "cps24-guide.pdf",
    "cps-guide.pdf",
    "cps26-guide.pdf",
    "cps-link.html",
    "shutdown.html",
    "iise.pdf",
    "iu.html",
    "gmt.html",
    "ventec.html",
    "hyundai.html",
    "pcc.html",
)


def demonstration(path):
    """O*NET OJ category 1 only. Keep unpublished bounds missing, including for zeros."""
    out = {}
    with ZipFile(path) as db:
        for d in data.read_table(db, "training_and_experience"):
            code = d["O*NET-SOC Code"]
            if code not in data.OCCUPATIONS or d["Scale ID"] != "OJ" or d["Category"] != "1":
                continue
            if code in out or d["Recommend Suppress"] != "N":
                raise ValueError("Ambiguous or suppressed OJ response")
            out[code] = {
                "pct": float(d["Data Value"]),
                "lower": float(d["Lower CI Bound"]) if d["Lower CI Bound"] else None,
                "upper": float(d["Upper CI Bound"]) if d["Upper CI Bound"] else None,
            }
    return out


def rebuild(root):
    folder = root / "capacity-180/work"
    docs = read(HERE / "bottleneck-files.json")["documents"]
    names = [*DOCUMENTS, *map(mobility.filename, mobility.PERIODS)]
    passages = data.verify(folder, {name: docs[name] for name in names})
    print(f"Verified {len(names)} labor inputs and {passages} source passages.")
    return {
        "scenarios": emergency.standard(),
        "tradeoff": emergency.tradeoff(),
        "training": data.training(folder / "onet.zip"),
        "demonstration": demonstration(folder / "onet.zip"),
        "sector_pairs": mobility.sector_pairs(folder / "j2j.gz"),
        "mobility": mobility.transitions(folder),
    }


def check_evidence(saved):
    training, short = saved["training"], saved["demonstration"]
    if set(training) != set(short) or set(training) != set(data.OCCUPATIONS):
        raise ValueError("Unexpected occupation list")
    for code, row in training.items():
        item = short[code]
        if (
            any(row["n_" + key] < 1 for key in ("OJ", "PT", "RW"))
            or not 0 <= item["pct"] <= row["OJ"][0]
            or (item["lower"] is None) != (item["upper"] is None)
            or (item["lower"] is not None and not item["lower"] <= item["pct"] <= item["upper"])
            or any(
                len(row[key]) != n
                or row[key] != sorted(row[key])
                or min(row[key]) < 0
                or max(row[key]) > 100.06
                for key, n in (("OJ", 3), ("PT", 3), ("RW", 1))
            )
        ):
            raise ValueError(f"Check O*NET percentages for {code}")
    m = saved["mobility"]
    if (
        m["months"] != len(mobility.PERIODS)
        or m["months"] != 58
        or m["complete_windows"] != {"1": 56, "3": 52}
        or m["records"] != 7_263_374
        or set(m["all_rows_4055"]) != set(map(mobility.filename, mobility.PERIODS))
        or min(m["all_rows_4055"].values()) < 1
        or m["all_rows_4055"]["jul22pub.zip"] != 250
        or sum(m["all_rows_4055"].values()) != 15_576
        or m["all_rows_4050_or_4060"] != 0
        or saved["sector_pairs"] != {"A-A": 8858, "A-S": 152440, "S-A": 152440}
    ):
        raise ValueError("Revisit file coverage or occupation coding")
    for step in ("1", "3"):
        groups = m["counts"][step]
        if len(groups) != 10:
            raise ValueError("Missing CPS comparison")
        for key, r in groups.items():
            both = r["production_in_manufacturing"]
            if not (
                0
                <= both
                <= r["manufacturing"]
                <= r["employed"]
                <= r["matched"]
                <= r["same_key"]
                <= r["eligible"]
                and r["matched"] > 0
                and both <= r["production"] <= r["employed"]
                and r["unallocated_both"] <= r["unallocated_manufacturing"] <= r["manufacturing"]
                and r["under_35_hours"] <= r["reported_hours"] <= r["eligible"]
                and (step != "1" or r["changed_both"] <= both)
                and (
                    step != "3"
                    or r["manufacturing_twice"] <= min(r["manufacturing"], r["linked_penultimate"])
                )
            ):
                raise ValueError(f"Invalid CPS counts for {step} {key}")


def check(root=None):
    saved = read(SAVED)
    check_evidence(saved)
    expected = (
        rebuild(root)
        if root is not None
        else {"scenarios": emergency.standard(), "tradeoff": emergency.tradeoff()}
    )
    if root is not None and saved.keys() != expected.keys():
        raise ValueError("Unexpected sections in saved results")
    for key, values in expected.items():
        if saved[key] != values:
            raise ValueError(f"Labor result changed in {key}")
    print(
        f"Checked {len(saved['scenarios'])} schedules, {saved['tradeoff']['policies']} policies, "
        f"{len(saved['training'])} occupations and 20 CPS groups across both lags."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="use public aggregates only")
    mode.add_argument("--root", type=Path, help="private root containing capacity-180/work")
    check(parser.parse_args().root)
