# Should a literature search save slots for citations?

[Protocol](protocol.md) · [Common ordering](ordering.md) · [Earlier search study](../question-search/) · [Replay](#replay)

The test uses the [NIST 2020 Precision Medicine topics](https://trec.nist.gov/data/precmed2020.html) and the lab's current local PubMed index. The 2017–19 judged numeric PMIDs are excluded even if attached to a different question. We use structured questions in place of free-text summaries. The first ranking compares equal numbers of candidate papers. The second asks whether a reader gets a better set of five.

## Replay

From the repository root with the private lists and grades together in one folder, verify the stored digests and score without reopening the literature. Use the locked Python environment.

```sh
D=.local/expansion-study
python research/search-expansion/score_expansion.py "$D" | diff - research/search-expansion/results.json
python -m pytest -q research/search-expansion
```

To rebuild, use a new private folder and the [earlier evidence study](../evidence-frontier/) numeric exclusion list. Set DB to the read-only full native PubMed database. The text search uses a temporary DuckDB table and no external service. It reads a large part of the local snapshot. Fetch topics and judgments separately. Copy only public code and aggregate outputs into Git.

```sh
D=.local/expansion-replay
mkdir -m 700 "$D"
cp .local/frontier/trec/pmids.json "$D/"
url=https://trec.nist.gov/data/precmed
curl -fsSL "$url/topics2020.xml" -o "$D/topics.xml"
python research/search-expansion/expand.py "$DB" "$D"
python research/search-expansion/ordering.py "$DB" "$D"
curl -fsSL "$url/qrels-reduced-phase1-treceval-2020.txt" -o "$D/grades.txt"
python research/search-expansion/score_expansion.py "$D" | diff - research/search-expansion/results.json
```
