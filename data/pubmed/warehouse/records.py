"""The XML boundary. Only this source walks records. All later steps use columns."""

import gzip
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pyarrow as pa
import pyarrow.parquet as pq

from .acquire import hash_file

TEXT = pa.string()
TEXTS = pa.list_(TEXT)
AUTHOR = pa.struct(
    [
        ("last_name", TEXT),
        ("fore_name", TEXT),
        ("initials", TEXT),
        ("suffix", TEXT),
        ("collective_name", TEXT),
        ("orcid", TEXT),
        ("affiliations", TEXTS),
    ]
)
HEADING = pa.struct(
    [
        ("ui", TEXT),
        ("descriptor", TEXT),
        ("major", pa.bool_()),
        ("qualifiers", TEXTS),
    ]
)
SCHEMA = pa.schema(
    [
        ("pmid", pa.int64()),
        ("event_id", pa.int64()),
        ("deleted", pa.bool_()),
        ("kind", TEXT),
        ("version", pa.int32()),
        ("year", pa.int16()),
        ("medline_date", TEXT),
        ("journal", TEXT),
        ("nlm_id", TEXT),
        ("issn", TEXT),
        ("title", TEXT),
        ("abstract", TEXT),
        ("doi", TEXT),
        ("pmc", TEXT),
        ("languages", TEXTS),
        ("publication_types", TEXTS),
        ("authors", pa.list_(AUTHOR)),
        ("mesh", pa.list_(HEADING)),
        ("keywords", TEXTS),
        ("reference_pmids", pa.list_(pa.int64())),
    ]
)
STRIDE = 1_000_000_000


def content(element):
    if element is not None:
        return "".join(element.itertext()).strip() or None
    return None


def author(a):
    return (
        a.findtext("LastName"),
        a.findtext("ForeName"),
        a.findtext("Initials"),
        a.findtext("Suffix"),
        content(a.find("CollectiveName")),
        next((i.text for i in a.findall("Identifier") if i.get("Source") == "ORCID"), None),
        [content(i) for i in a.findall("AffiliationInfo/Affiliation")],
    )


def heading(h):
    d = h.find("DescriptorName")
    return (
        d.get("UI"),
        d.text,
        d.get("MajorTopicYN") == "Y",
        [q.text for q in h.findall("QualifierName")],
    )


def abstract(article):
    sections = []
    for section in article.findall("Abstract/AbstractText"):
        text = content(section)
        if text:
            label = section.get("Label")
            sections.append(f"{label}: {text}" if label else text)
    return "\n".join(sections) or None


def citation(node):
    book = node.tag == "PubmedBookArticle"
    doc = node.find("BookDocument" if book else "MedlineCitation")
    article = doc if book else doc.find("Article")
    pmid = doc.find("PMID")
    date = article.find("Book/PubDate" if book else "Journal/JournalIssue/PubDate")
    date_text = date.findtext("MedlineDate")
    year = re.search(r"\b[12][0-9]{3}\b", date.findtext("Year") or date_text or "")
    details = node.find("PubmedBookData" if book else "PubmedData")
    ids = {}
    if details is not None:
        ids = {e.get("IdType"): e.text for e in details.findall("ArticleIdList/ArticleId")}
    if book:
        ids.update({e.get("IdType"): e.text for e in doc.findall("ArticleIdList/ArticleId")})
    refs = doc if book else details
    cited = []
    if refs is not None:
        for r in refs.iter("Reference"):
            for i in r.findall("ArticleIdList/ArticleId"):
                if i.get("IdType", "pubmed") == "pubmed" and i.text and i.text.isdecimal():
                    cited.append(int(i.text))
    return {
        "pmid": int(pmid.text),
        "deleted": False,
        "kind": "book" if book else "article",
        "version": int(pmid.get("Version", "1")),
        "year": int(year.group()) if year else None,
        "medline_date": date_text,
        "journal": content(article.find("Book/BookTitle" if book else "Journal/Title")),
        "nlm_id": doc.findtext("MedlineJournalInfo/NlmUniqueID"),
        "issn": doc.findtext("MedlineJournalInfo/ISSNLinking") or article.findtext("Journal/ISSN"),
        "title": content(article.find("ArticleTitle")) or content(article.find("Book/BookTitle")),
        "abstract": abstract(article),
        "doi": ids.get("doi")
        or next(
            (
                e.text
                for e in article.findall("ELocationID")
                if e.get("EIdType") == "doi" and e.get("ValidYN") != "N"
            ),
            None,
        ),
        "pmc": ids.get("pmc") or ids.get("pmcid"),
        "languages": [e.text for e in article.findall("Language")],
        "publication_types": [e.text for e in article.iter("PublicationType")],
        "authors": [
            author(a)
            for group in article.findall("AuthorList")
            if group.get("Type") != "editors"
            for a in group.findall("Author")
        ],
        "mesh": [heading(h) for h in doc.findall("MeshHeadingList/MeshHeading")],
        "keywords": [content(e) for e in doc.findall("KeywordList/Keyword")],
        "reference_pmids": cited,
    }


def events(stream, number):
    tree = ET.iterparse(stream, events=("start", "end"))
    _, root = next(tree)
    if root.tag != "PubmedArticleSet":
        raise ValueError(f"Unexpected NLM root {root.tag}")
    depth = 0
    ordinal = 0
    for action, node in tree:
        if action == "start":
            depth += 1
            continue
        depth -= 1
        if depth != 0:
            continue
        if node.tag == "DeleteCitation":
            rows = [{"pmid": int(p.text), "deleted": True} for p in node.findall("PMID")]
            if not rows:
                raise ValueError("Empty DeleteCitation")
        elif node.tag in ("PubmedArticle", "PubmedBookArticle"):
            rows = (citation(node),)
        else:
            raise ValueError(f"Unexpected record {node.tag}")
        for row in rows:
            ordinal += 1
            if ordinal >= STRIDE or row["pmid"] <= 0:
                raise ValueError("Invalid ordinal or PMID")
            row["event_id"] = number * STRIDE + ordinal
            yield row
        root.clear()
    if not ordinal:
        raise ValueError("No records in NLM file")


def write_source(output: Path, params):
    path = Path(params["path"])
    if hash_file(path, "md5") != params["md5"]:
        raise ValueError(f"Source checksum mismatch: {path.name}")
    with gzip.open(path) as stream, pq.ParquetWriter(output, SCHEMA, compression="zstd") as writer:
        batch = []
        for row in events(stream, params["number"]):
            batch.append(row)
            if len(batch) == 2048:
                writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                batch.clear()
        if batch:
            writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
