"""Build an offline warehouse from invented records. Use --root NEW_DIR to keep it."""

import argparse
import gzip
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import acquire, intervals, literature, native, snapshot

# These local identifiers and texts are entirely synthetic, even though the XML
# uses the field names expected by the PubMed reader.
BASELINE = """
<PubmedArticle>
  <MedlineCitation><PMID>1</PMID><Article>
    <Journal><JournalIssue><PubDate><Year>2015</Year></PubDate></JournalIssue></Journal>
    <ArticleTitle>Placeholder before revision</ArticleTitle>
  </Article></MedlineCitation>
</PubmedArticle>
<PubmedArticle>
  <MedlineCitation><PMID>2</PMID><Article>
    <Journal><JournalIssue><PubDate><Year>2016</Year></PubDate></JournalIssue></Journal>
    <ArticleTitle>Placeholder before deletion</ArticleTitle>
  </Article></MedlineCitation>
</PubmedArticle>
<PubmedArticle>
  <MedlineCitation><PMID>3</PMID><Article>
    <Journal><JournalIssue><PubDate><Year>2018</Year></PubDate></JournalIssue></Journal>
    <ArticleTitle>Synthetic biliary tract cancer registry</ArticleTitle>
    <Abstract><AbstractText>Observational registry. Adjusted OR 1.20 (95% CI 0.80-1.80).
    Example fraction 5/20 (20%).</AbstractText></Abstract>
  </Article></MedlineCitation>
  <PubmedData><ReferenceList><Reference><ArticleIdList>
    <ArticleId IdType="pubmed">1</ArticleId>
  </ArticleIdList></Reference></ReferenceList></PubmedData>
</PubmedArticle>
"""

UPDATE = """
<PubmedArticle>
  <MedlineCitation><PMID Version="2">1</PMID><Article>
    <Journal><JournalIssue><PubDate><Year>2015</Year></PubDate></JournalIssue></Journal>
    <ArticleTitle>Synthetic cholangiocarcinoma cohort</ArticleTitle>
    <Abstract><AbstractText>Retrospective cohort. Adjusted odds ratio 1.50
    (95% CI 1.20-1.85), p = .82. Residual confounding.</AbstractText></Abstract>
  </Article></MedlineCitation>
</PubmedArticle>
<DeleteCitation><PMID>2</PMID></DeleteCitation>
<PubmedArticle>
  <MedlineCitation><PMID>4</PMID><Article>
    <Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal>
    <ArticleTitle>Synthetic example of evidence retrieval</ArticleTitle>
    <Abstract><AbstractText>Bayesian model of information costs.</AbstractText></Abstract>
  </Article></MedlineCitation>
  <PubmedData><ReferenceList><Reference><ArticleIdList>
    <ArticleId IdType="pubmed">1</ArticleId>
  </ArticleIdList></Reference></ReferenceList></PubmedData>
</PubmedArticle>
"""


def build(root):
    """Only create a new directory. Never update a real warehouse."""
    root.mkdir(parents=True, exist_ok=False, mode=0o700)
    rows = []
    for number, (section, body) in enumerate([("baseline", BASELINE), ("updatefiles", UPDATE)], 1):
        source = acquire.Source(section, f"pubmed00n{number:04d}.xml.gz")
        path = root / "raw" / source.path
        xml = f"<PubmedArticleSet>{body}</PubmedArticleSet>".encode()
        acquire.atomic(path, gzip.compress(xml, mtime=0))
        rows.append(
            dict(
                section=section,
                name=source.name,
                size=path.stat().st_size,
                md5=acquire.hash_file(path, "md5"),
            )
        )
    acquire.atomic(root / "full-sources.json", acquire.encode(rows))
    snapshot.validate(rows, sample=False)
    manifest = snapshot.assemble(root, "full", rows, None, workers=1)
    manifest.update(
        synthetic=True, credit="Synthetic demo. All records and identifiers are invented."
    )
    snapshot.install(root, manifest)
    native.sync(root, manifest)
    with snapshot.connect(None, native.path(root, "full")) as db:
        intervals.materialize(db)
    literature.build(root)


def run(root):
    print("Synthetic demonstration. All identifiers and reported numbers are invented.")
    build(root)
    with native.open_local(root, "full") as db:
        db.sql("""SELECT pmid AS synthetic_id, citing_pmids, estimate, ci_low, ci_high,
                         p_value, signal
                  FROM studies JOIN reported_intervals USING (pmid) ORDER BY pmid""").show()


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Keep the demo in a new directory")
    target = parser.parse_args().root
    if target:
        if target.exists():
            parser.error("--root must name a new directory")
        run(target.resolve())
    else:
        with TemporaryDirectory() as tmp:
            run(Path(tmp) / "demo")
