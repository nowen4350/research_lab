"""Screen trial registry text for an unaided repeat and audit the reviewed designs."""

import argparse
import hashlib
import json
import math
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
API = "https://clinicaltrials.gov/api/v2/studies"
AI = (
    '("artificial intelligence" OR "deep learning" OR "computer-aided" OR "computer aided" OR '
    '"computer-assisted" OR "machine learning" OR "decision support" OR "large '
    'language model" OR AI)'
)


def anywhere(terms: str) -> str:
    fields = (
        "ArmGroupDescription",
        "InterventionDescription",
        "BriefSummary",
        "DetailedDescription",
    )
    return "(" + " OR ".join(f"AREA[{field}]({terms})" for field in fields) + f") AND {AI}"


QUERIES = {
    "unaided": anywhere(
        'unaided OR unassisted OR "without AI" OR "without artificial intelligence" OR '
        '"without assistance"'
    ),
    "repeat": anywhere(
        '"second read" OR "second reading" OR "second look" OR "second review" OR '
        '"re-read" OR reread OR '
        '"second pass" OR "read twice" OR "second interpretation" OR "re-evaluate" OR '
        '"reassess their" OR '
        '"second opinion"'
    ),
    "reader": anywhere('radiologists OR readers OR radiographs OR "chest x-ray" OR mammograms')
    + " AND "
    + anywhere(
        '"initial diagnosis" OR "initial interpretation" OR "first read" OR "independent '
        'read" OR sequential OR '
        '"revise" OR "delayed" OR "washout" OR "wash-out"'
    ),
    "chest film": (
        '("chest x-ray" OR "chest radiograph" OR "chest radiography" OR "chest X ray") AND '
    )
    + AI,
    "again": anywhere(
        '"again without" OR "both sessions" OR "both phases" OR "both rounds" OR "both '
        'reads" OR "both readings" OR '
        '"second time" OR "second session" OR "second round" OR "second assessment" OR '
        '"second diagnosis"'
    ),
    "revise": anywhere(
        '"final diagnosis" OR "final answer" OR "final decision" OR "final '
        'interpretation" OR "revised diagnosis" OR '
        'reconsider OR "revise their" OR "initial answer" OR "initial decision" OR '
        '"initial assessment"'
    )
    + " AND (clinicians OR physicians OR readers OR radiologists OR dermatologists OR participants)"
    + " AND AREA[DesignAllocation]RANDOMIZED",
    "sham": anywhere('sham OR placebo OR "learning effect" OR "practice effect" OR "test-retest"')
    + " AND (readers OR radiologists OR clinicians OR images OR imaging)",
}

NO_AI = (
    r"(?:unaided|unassisted|without[^.]{0,30}\b(?:AI|artificial|CAD|assist\w*|aid"
    r"|help|algorithm|decision|LLM)\b"
    r"|no AI|sham)"
)
AGAIN = (
    r"(?:\bsecond\b|\btwice\b|\bagain\b|\brepeat|re-?read|re-?review|reconsider"
    r"|reassess|re-?evaluat"
    r"|\brevis(?:e|it)|\b(?:both|two) (?:reading )?(?:phases|sessions|rounds|reads"
    r"|readings|periods)"
    r"|(?:learning|practice) effect|test-retest|intra-?(?:reader|observer))"
)
REPEAT = re.compile(rf"{NO_AI}[^.]{{0,160}}{AGAIN}|{AGAIN}[^.]{{0,160}}{NO_AI}", re.I)
TASK = re.compile(
    r"radiolog|radiograph|x-?ray|image|imaging|mammog|\bCT\b|\bMRI\b|\bECG\b|vignette"
    r"|\bcases\b|diagnos",
    re.I,
)


def fetch(query: str) -> list[dict]:
    studies, token = [], None
    while True:
        params = {"query.term": query, "pageSize": 200, "fields": "protocolSection,hasResults"}
        if token:
            params["pageToken"] = token
        with urllib.request.urlopen(f"{API}?{urllib.parse.urlencode(params)}", timeout=50) as reply:
            page = json.load(reply)
        studies += page["studies"]
        token = page.get("nextPageToken")
        if not token:
            return studies


def identifier(study: dict) -> str:
    return study["protocolSection"]["identificationModule"]["nctId"]


def passages(study: dict) -> list[str]:
    """Registry sentences that put an unaided read near a repeat."""
    protocol = study["protocolSection"]
    arms = protocol.get("armsInterventionsModule", {})
    words = protocol.get("descriptionModule", {})
    blocks = [
        f"{x.get('label', '')}: {x.get('description', '')}" for x in arms.get("armGroups", [])
    ]
    blocks += [x.get("description", "") for x in arms.get("interventions", [])]
    blocks += [words.get("briefSummary", ""), words.get("detailedDescription", "")]
    if not TASK.search(" ".join(blocks)):
        return []
    return [
        block[max(0, m.start() - 60) : m.end() + 80]
        for block in blocks
        for m in REPEAT.finditer(block)
    ]


def digest(ids) -> str:
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def summarize(batches: dict[str, list[dict]]) -> tuple[dict, dict[str, list[str]]]:
    records = {identifier(study): study for studies in batches.values() for study in studies}
    flagged = {key: found for key, study in sorted(records.items()) if (found := passages(study))}
    counts = {
        "queries": {name: len(studies) for name, studies in batches.items()},
        "distinct": len(records),
        "distinct_sha256": digest(records),
        "flagged": len(flagged),
        "flagged_ids": list(flagged),
    }
    return counts, flagged


def classify(design: dict) -> str:
    """Unknown fields never count as evidence for the control."""
    delayed = all(
        design[key] is True for key in ("ai_group_first_unaided", "ai_group_second_with_ai")
    )
    repeat = all(
        design[key] is True for key in ("no_ai_group_unaided_twice", "same_reader", "same_image")
    )
    if not (delayed and repeat):
        return "no matching repeat control"
    if design["groups_randomized"] is None:
        return "repeat control, allocation not stated"
    return (
        "randomized repeat control"
        if design["groups_randomized"]
        else "repeat control, not randomized"
    )


def contrast_se(aided: int, control: int, sd: float = 1.0) -> float:
    """Standard error of the between-group difference in mean reader change, equal spread."""
    return sd * math.sqrt(1 / aided + 1 / control)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--fetch", type=Path, metavar="DIR", help="query the live registry into a new private file"
    )
    mode.add_argument(
        "--replay", type=Path, metavar="DIR", help="rescreen a saved response and compare counts"
    )
    args = parser.parse_args()
    review = json.loads((HERE / "registry.json").read_text())
    if args.fetch:
        args.fetch.mkdir(parents=True, exist_ok=True)
        if any(
            (args.fetch / name).exists() for name in ("registry-raw.json", "registry-flagged.json")
        ):
            parser.error("Choose a new directory for this snapshot")
        with ThreadPoolExecutor(4) as pool:
            batches = dict(zip(QUERIES, pool.map(fetch, QUERIES.values()), strict=True))
        with (args.fetch / "registry-raw.json").open("x") as out:
            json.dump(batches, out)
    source = args.replay or args.fetch
    if source:
        counts, flagged = summarize(json.loads((source / "registry-raw.json").read_text()))
        if args.fetch:
            with (source / "registry-flagged.json").open("x") as out:
                json.dump(flagged, out, indent=1)
        print(
            json.dumps(
                {key: value for key, value in counts.items() if key != "flagged_ids"}, indent=2
            )
        )
        if args.replay and counts != review["screen"]:
            raise SystemExit("saved response does not match registry.json")
    for design in review["designs"]:
        label = classify(design)
        if label != design["label"]:
            raise SystemExit(f"{design['id']}: expected {design['label']}, got {label}")
        print(f"{design['id']:12} {design['modality']:14} {label}")


if __name__ == "__main__":
    main()
