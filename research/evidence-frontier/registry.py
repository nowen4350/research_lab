"""Read focused public ClinicalTrials.gov v2 fields. No contacts or individual data."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://clinicaltrials.gov/api/v2/"
FILTER = "AREA[StudyType]INTERVENTIONAL AND AREA[DesignAllocation]RANDOMIZED"
FIELDS = (
    "NCTId,BriefTitle,Acronym,OverallStatus,StartDateStruct,PrimaryCompletionDateStruct,"
    "StudyFirstPostDate,LastUpdatePostDate,Phase,StudyType,DesignAllocation,PrimaryOutcomeMeasure,"
    "EnrollmentInfo,Condition,ReferencePMID,ReferenceType,HasResults,ResultsFirstPostDate"
)
SEARCHES = {
    "biliary": {"query.cond": '"Cholangiocarcinoma" OR "Biliary Tract Cancer"'},
    "breast": {
        "query.cond": '"Breast Cancer" OR "Dense Breasts"',
        "query.term": '(mammography OR "breast MRI" OR "breast density" '
        "OR tomosynthesis) AND screening",
    },
    "gastric": {
        "query.cond": '"Gastric Cancer" OR "Stomach Cancer" OR "Helicobacter pylori"',
        "query.term": '("H. pylori" OR Helicobacter) AND ("gastric cancer" OR "stomach cancer")',
    },
}


def request(path, params=None):
    url = BASE + path + ("?" + urlencode(params) if params else "")
    for attempt in range(4):
        time.sleep(1)
        try:
            req = Request(url, headers={"User-Agent": "ResearchLab/0.1 (public research metadata)"})
            with urlopen(req, timeout=40) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as exc:
            if isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429:
                raise
            if attempt == 3:
                raise
            time.sleep(2**attempt * 3)
    raise AssertionError("unreachable")


def retrieve(query, fetch=request, *, randomized=True, fields=FIELDS):
    params = {
        **query,
        "fields": fields,
        "countTotal": "true",
        "pageSize": 250,
    }
    if randomized:
        params["filter.advanced"] = FILTER
    unique = {}
    total = None
    while True:
        page = fetch("studies", params)
        if total is None:
            total = page["totalCount"]
        if not total or not page["studies"]:
            raise ValueError("No studies on page")
        for study in page["studies"]:
            p = study["protocolSection"]
            trial_id = p["identificationModule"]["nctId"]
            design = p.get("designModule", {}).get("designInfo", {})
            if trial_id in unique or (randomized and design.get("allocation") != "RANDOMIZED"):
                raise ValueError(f"Unexpected study {trial_id}")
            unique[trial_id] = study
        # A full last page can include a token even after every ID was returned.
        if len(unique) == total or not page.get("nextPageToken"):
            break
        params["pageToken"] = page["nextPageToken"]
    if len(unique) != total:
        raise ValueError("Registry changed during paging")
    return unique


def crawl(destination):
    if destination.exists():
        raise FileExistsError("Keep the old snapshot. Choose a new destination.")
    version = request("version")
    groups = {}
    for name, query in SEARCHES.items():
        groups[name] = retrieve(query)
        print(name, len(groups[name]), flush=True)
    if version != request("version"):
        raise ValueError("Registry changed during retrieval. Repeat after the update.")
    data = {"version": version, "rules": SEARCHES, "filter": FILTER, "studies": groups}
    with destination.open("x") as stream:
        json.dump(data, stream, sort_keys=True)
        stream.write("\n")
    print(version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    crawl(parser.parse_args().destination)
