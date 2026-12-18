"""Check possible reading formats for public PMC IDs. Keep the private queue local."""

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

ARCHIVE = "https://pmc-oa-opendata.s3.amazonaws.com/"
BIOC = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/"


def read(url):
    return subprocess.check_output(
        [
            "curl",
            "-fsSL",
            "--retry",
            "1",
            "--retry-max-time",
            "30",
            "--connect-timeout",
            "5",
            "--max-time",
            "20",
            "--max-filesize",
            "12000000",
            url,
        ],
        stderr=subprocess.DEVNULL,
    )


def check(pmc, fetch=read):
    if type(pmc) is not int or pmc < 1:
        raise ValueError("Expected a numeric PMC identifier")
    pid = f"PMC{pmc}"
    root = ElementTree.fromstring(fetch(f"{ARCHIVE}?list-type=2&prefix={pid}.&max-keys=1000"))
    if root.findtext("{*}IsTruncated") != "false":
        return "check_listing"
    versions = [
        int(m[1])
        for k in root.findall(".//{*}Key")
        if (m := re.fullmatch(rf"{pid}\.(\d+)/{pid}\.\1\.json", k.text or ""))
    ]
    if not versions:
        doc = ElementTree.fromstring(fetch(f"{BIOC}{pid}/unicode")).find("document")
        if (
            doc is not None
            and doc.findtext("id") == pid
            and any(
                p.findtext("infon[@key='section_type']")
                in {"INTRO", "METHODS", "RESULTS", "DISCUSS", "CONCL"}
                and p.findtext("text", "").strip()
                for p in doc.findall("passage")
            )
        ):
            return "bioc"
        return "check_source"
    v = max(versions)
    stem = f"{ARCHIVE}{pid}.{v}/{pid}.{v}"
    record = json.loads(fetch(stem + ".json"))
    if (
        record.get("pmcid") != pid
        or record.get("version") != v
        or record.get("is_retracted") is not False
        or record.get("is_pmc_openaccess") is not True
    ):
        return "check_metadata"
    article = ElementTree.fromstring(fetch(stem + ".xml"))
    if not any(
        e.get("pub-id-type") in {"pmc", "pmcid"}
        and (e.text or "").strip().removeprefix("PMC") == str(pmc)
        for e in article.findall("front/article-meta/article-id")
    ):
        return "check_identity"
    if any("".join(p.itertext()).strip() for p in article.findall("body//p")):
        return "xml"
    if record.get("pdf_url"):
        data = fetch(stem + ".pdf")
        if data.startswith(b"%PDF-") and b"%%EOF" in data[-800:]:
            return "pdf_file"
    return "check_body"


def survey(queue, fetch=read):
    if (
        not isinstance(queue, list)
        or not queue
        or any(
            not isinstance(row, dict) or type(row.get("pmc")) is not int or row["pmc"] < 1
            for row in queue
        )
    ):
        raise ValueError("Need a nonempty list of numeric PMC identifiers")
    counts = Counter()
    for pmc in sorted({r["pmc"] for r in queue}):
        try:
            counts[check(pmc, fetch)] += 1
        except (subprocess.CalledProcessError, ElementTree.ParseError, ValueError, AttributeError):
            counts["check_request"] += 1
    return dict(counts)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("queue", type=Path, help="private review.json from score.py --queue")
    args = p.parse_args()
    result = survey(json.loads(args.queue.read_bytes()))
    print(json.dumps(result, sort_keys=True))
    if any(name.startswith("check_") for name in result):
        raise SystemExit("Unresolved records need a manual check. Preserve their unknown grades.")
