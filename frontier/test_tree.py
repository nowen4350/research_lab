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
        "warehouse/objects/key/data.duckdb",
        "warehouse/objects/key/receipt.json",
        "warehouse/mart-drafts/stats-v2.json",
        "research/study/predictions.json",
        "research/study/review.json",
        "research/study/review-answers.json",
        "research/study/policy-input.json",
        "research/study/ManyLabs2.rds",
        "research/study/flights.rda",
        "research/study/flights.Rda",
        "research/study/flights.csv",
        "research/study/data_public.txt.gz",
        "research/study/clickstream_public.txt.gz",
        "research/study/debrief_responses_osf.xlsx",
        "research/study/arrivals.csv.gz",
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
    "scope", ["releases", "data/provider", "data/marts/locks", "research/study"]
)
def test_release_files_are_append_only(tmp_path, scope):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    folder = tmp_path / scope
    folder.mkdir(parents=True)
    old = folder / "lab-v1.json"
    old.write_text("pin")
    git("add", ".")
    git("-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "first")
    (folder / "lab-v2.json").write_text("new")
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
    with pytest.raises(ValueError, match="lab-v1.json"):
        audit(tmp_path)
