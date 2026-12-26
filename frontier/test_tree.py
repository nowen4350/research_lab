import subprocess

import pytest
from check_tree import ROOT, audit


def test_index_gate(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    with pytest.raises(ValueError, match="Empty"):
        audit(tmp_path)
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    public = ["research/study/results.json", "frontier/graphs/topic.json", "data/read.py"]
    private = [
        ".local/notes.json",
        "research/study/inputs.duckdb.wal",
        "research/reallocation/cn-vn-2025-10-00.json",
        "research/reallocation/scope.html",
        "research/supply-review/snapshot.json",
        "research/supply-review/sample/queue-bids.json",
        "research/supply-review/reader.json",
        "research/supply-review/returned.json",
        "research/supply-review/year/company-x.json",
        "research/supply-review/pair-review.json",
        "research/supply-review/nb-idv.json",
        "research/supply-review/emm-list.json",
        "research/supply-review/IMDB2610.ZIP",
        "research/supply-review/sub/procurement-waivers.csv",
        "research/supply-review/details.html",
        "research/supply-review/SP800022C0009.json",
        "warehouse/objects/key/data.duckdb",
        "warehouse/objects/key/receipt.json",
        "warehouse/mart-drafts/stats-v2.json",
        "research/study/predictions.json",
        "research/study/review.json",
        "research/study/review-answers.json",
        "research/study/policy-input.json",
        "research/second-read/registry-raw.json",
        "research/second-read/registry-flagged.json",
        "research/study/ManyLabs2.rds",
        "research/study/flights.rda",
        "research/study/flights.Rda",
        "research/study/flights.csv",
        "research/study/data_public.txt.gz",
        "research/study/clickstream_public.txt.gz",
        "research/study/debrief_responses_osf.xlsx",
        "research/study/arrivals.csv.gz",
        "research/production-graph/fy2018-2018.json",
        "research/production-graph/fy2018-2018.status",
        "research/production-graph/evidence/nist.json",
        "research/data-centers/november_generator2026.xlsx",
        "research/data-centers/terawulf.html",
        "research/data-centers/dom-2025.txt",
        "research/data-centers/dom-2025-p5.png",
        "research/data-centers/timelines_by_chip.csv",
        "research/data-centers/2604.07345.md",
        "research/data-centers/hits.json",
        "research/data-centers/pub-cu.json",
        "research/production-graph/poppy.json",
        "research/production-graph/berkeley.xlsx",
        "research/production-graph/cs-hits.json",
        "research/production-graph/eess-hits.json",
        "research/production-graph/2504.17249.txt",
        "research/production-graph/roarm.html",
        "research/production-graph/physics-hits.json",
        "research/production-graph/attribution.json",
        "research/study/departures.json.gz",
        "research/study/replication.RData",
        "data/topics-2015-B.xml",
        "data/qrels-treceval-2014.txt",
        "other/corpus.parquet",
        "data/funding/receipt.json",
        "research/grant-traces/funding-years-0123.tsv",
        "research/grant-traces/review-choices-abcd.json",
        "data/funding/NIH-links-2024.zip.partial",
        "private notes.sqlite3-shm",
    ]
    for path in public + private:
        item = tmp_path / path
        item.parent.mkdir(exist_ok=True, parents=True)
        item.write_text("fixture")
    git("add", ".")
    assert audit(tmp_path) == len(public) + 1
    git("add", "-f", *private)
    with pytest.raises(ValueError) as result:
        audit(tmp_path)
    for path in private:
        assert path in str(result.value)


@pytest.mark.parametrize(
    ("published", "added"),
    [
        *(
            (f"{scope}/lab-v1.json", f"{scope}/lab-v2.json")
            for scope in ("releases", "data/provider", "data/marts/locks", "research/study")
        ),
        ("research/study/lock.json", "research/study/results.json"),
        ("research/study/rank-lock.json", "research/study/other-lock.json"),
        ("research/study/protocol.md", "research/study/new-protocol.md"),
        ("research/study/rank-protocol.md", "research/study/other-protocol.md"),
    ],
)
def test_published_files_are_append_only(tmp_path, published, added):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    old = tmp_path / published
    old.parent.mkdir(parents=True)
    old.write_text("pin")
    git("add", ".")
    git("-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "first")
    (tmp_path / added).write_text("new")
    git("add", ".")
    assert audit(tmp_path) == 2
    old.write_text("changed")
    with pytest.raises(ValueError, match="new version"):
        audit(tmp_path)
    git("add", ".")
    with pytest.raises(ValueError, match="new version"):
        audit(tmp_path)
    old.unlink()
    git("add", "-u")
    with pytest.raises(ValueError, match="new version"):
        audit(tmp_path)
    git("branch", "published", "HEAD")
    git("branch", "--set-upstream-to=published")
    git("-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "oops")
    with pytest.raises(ValueError, match=published):
        audit(tmp_path)


def test_study_results_and_notes_stay_editable(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    study = tmp_path / "research/study"
    study.mkdir(parents=True)
    files = [study / name for name in ("results.json", "protocol-notes.md", "blocks.json")]
    for path in files:
        path.write_text("first")
    git("add", ".")
    git("-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "first")
    for path in files:
        path.write_text("second")
    assert audit(tmp_path) == 3
