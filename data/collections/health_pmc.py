"""Select, fetch and read a pinned set of PubMed Central open access articles.

`python -m data.collections.health_pmc NEW.json` records a new selection. Refresh reads only the
committed selection, so a changed or withdrawn article fails its MD5 instead of silently moving.
"""

import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

BUCKET = "https://pmc-oa-opendata.s3.amazonaws.com/"
SEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
SELECTION = Path(__file__).with_name("health-pmc-v1.json")
# The fragment names the selection in the release lock. Transfers use the article URLs.
URL = BUCKET + "#health-pmc-v1"
BLOCKS = {"p", "title", "label", "sec", "td", "th", "list-item", "caption", "break"}
LICENSES = {"CC BY", "CC0"}
QUERY = (
    '(pharmacovigilance[Title] OR "drug safety"[Title] OR "drug recalls"[Title] '
    'OR "drug shortages"[Title] OR Medicare[Title]) AND "open access"[filter] '
    'AND ("cc by license"[filter] OR "cc0 license"[filter]) AND 2023/01/01:2025/12/31[pdat]'
)


def get(url, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            with urlopen(url, timeout=60) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code < 500 or attempt == attempts:
                raise
        except OSError:
            if attempt == attempts:
                raise


def locate(number):
    """Return the newest version's identity, or a reason for leaving the article out."""
    listing = get(BUCKET + "?" + urlencode({"list-type": 2, "prefix": f"PMC{number}."})).decode()
    versions = re.findall(rf"<Key>PMC{number}\.(\d+)/PMC{number}\.\1\.json</Key>", listing)
    if not versions:
        return number, "not in bucket"
    article = f"PMC{number}.{max(map(int, versions))}"
    meta = json.loads(get(f"{BUCKET}{article}/{article}.json"))
    if not meta["is_pmc_openaccess"] or meta["license_code"] not in LICENSES:
        return number, "license"
    if meta["is_retracted"]:
        return number, "retracted"
    if not meta.get("xml_url"):
        return number, "no xml"
    return article, [meta["xml_url"].split("md5=")[1], meta["license_code"]]


def select(query=QUERY):
    params = {"db": "pmc", "retmode": "json", "retmax": 9999, "term": query}
    result = json.loads(get(SEARCH + "?" + urlencode(params)))["esearchresult"]
    if len(result["idlist"]) != int(result["count"]) or not result["idlist"]:
        raise ValueError("Incomplete PMC search")
    with ThreadPoolExecutor(16) as pool:
        found = dict(pool.map(locate, sorted(result["idlist"], key=int)))
    excluded = {}
    for value in found.values():
        if isinstance(value, str):
            excluded[value] = excluded.get(value, 0) + 1
    return {
        "query": query,
        "matched": len(found),
        "excluded": excluded,
        "articles": {k: v for k, v in found.items() if not isinstance(v, str)},
    }


def encode(selection):
    rows = ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in selection["articles"].items())
    head = json.dumps({k: v for k, v in selection.items() if k != "articles"}, indent=1)
    return head[:-2] + ',\n "articles": {\n' + rows + "\n}}\n"


def article_xml(item):
    article, (md5, _) = item
    data = get(f"{BUCKET}{article}/{article}.xml")
    if hashlib.md5(data).hexdigest() != md5:
        raise ValueError(f"{article} differs from the pinned selection")
    return article + ".xml", data


def download(url):
    from .fetch import LIMIT, packed

    if url == BUCKET + "#case-selection":
        selection = SELECTION.with_name("biliary-selection.json")
    elif url == URL:
        selection = SELECTION
    else:
        raise ValueError("Unknown PMC selection")
    pinned = json.loads(selection.read_text())["articles"]
    with ThreadPoolExecutor(16) as pool:
        files = dict(pool.map(article_xml, sorted(pinned.items())))
    data = packed({"selection.json": json.dumps(pinned, sort_keys=True).encode(), **files})
    if len(data) > LIMIT:
        raise ValueError("PMC selection exceeds the transfer limit")
    return data


def pieces(node):
    yield node.text or ""
    for child in node:
        yield from pieces(child)
        # Inline markup joins words. Paragraphs, headings and table cells separate them.
        yield " " if child.tag in BLOCKS else ""
        yield child.tail or ""


def words(node):
    return " ".join("".join(pieces(node)).split())


def first(root, *paths):
    return next((words(n) for p in paths if (n := root.find(p)) is not None and words(n)), None)


def parse(article, license, data):
    root = ET.fromstring(data)
    root = root if root.tag == "article" else root.find(".//article")
    meta = root.find("front/article-meta")
    years = [y.text for y in meta.findall("pub-date/year") if y.text]
    pmcid, version = article.split(".")
    row = {
        "pmcid": pmcid,
        "version": version,
        "pmid": first(meta, "article-id[@pub-id-type='pmid']"),
        "doi": first(meta, "article-id[@pub-id-type='doi']"),
        "article_type": root.get("article-type"),
        "journal": first(root, "front/journal-meta//journal-title"),
        "year": min(years) if years else None,
        "title": first(meta, "title-group/article-title"),
        "abstract": first(meta, "abstract"),
        "license": license,
    }
    # Top-level sections in reading order. Text outside a section is kept without a heading.
    sections, loose = [], []

    def flush():
        if body := " ".join(filter(None, map(words, loose))):
            sections.append((None, body))
        loose.clear()

    for node in root.find("body") if root.find("body") is not None else []:
        if node.tag == "sec":
            flush()
            body = " ".join(filter(None, (words(n) for n in node if n.tag != "title")))
            if body:
                sections.append((first(node, "title"), body))
        else:
            loose.append(node)
    flush()
    return row, [
        {"pmcid": pmcid, "ordinal": str(i), "heading": heading, "body": body}
        for i, (heading, body) in enumerate(sections, 1)
    ]


def tables(archive):
    pinned = json.loads(archive.read("selection.json"))
    if {a + ".xml" for a in pinned} | {"selection.json"} != set(archive.namelist()):
        raise ValueError("PMC archive differs from its selection")
    articles, sections = [], []
    for article, (_, license) in pinned.items():
        row, parts = parse(article, license, archive.read(article + ".xml"))
        articles.append(row)
        sections += parts
    return {"articles": articles, "article_sections": sections}


if __name__ == "__main__":
    selection = select()
    with open(sys.argv[1], "x") as out:
        out.write(encode(selection))
    print(
        selection["matched"], "matched", len(selection["articles"]), "kept", selection["excluded"]
    )
