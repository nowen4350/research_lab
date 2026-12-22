# Should a literature search save slots for citations?

[Protocol](protocol.md) · [Common ordering](ordering.md) · [Earlier search study](../question-search/) · [Replay](#replay)

The test uses the [NIST 2020 Precision Medicine topics](https://trec.nist.gov/data/precmed2020.html) and the lab's current local PubMed index. The 2017–19 judged numeric PMIDs are excluded even if attached to a different question. We use structured questions in place of free-text summaries. The first ranking compares equal numbers of candidate papers. The second asks whether a reader gets a better set of five.

## What happened

**Keep the text search for now.** Exchanging the last 20 text matches per topic for references uncovered 15 additional top-grade matches and displaced 59 known ones. Only 102 of the 620 incoming references had grades. This failed the [prespecified test](protocol.md). We cannot conclude that the displaced papers were better.

[Rankings commitment](commitment.json) · [Scores](results.json) · [Post-score audit](audit.json)

We withheld the [2020 phase-one judgments](https://trec.nist.gov/data/precmed2020.html) until both ranking digests were [committed](https://github.com/nowen4350/research_lab/commit/4a1edcd). This is a local replay with public benchmarks. All 40 topics received 100 papers in each arm, including 20 new references per topic. The reduced grade file includes only 31 topics (17,366 judgments, 1,192 grade-2 topic-paper pairs). NIST omitted nine with two or fewer relevant documents. Never count those as failures. Relevance can include animal evidence under the [track guidelines](https://trec.nist.gov/pubs/trec29/papers/OVERVIEW.PM.pdf).

| Budget and order | Known grade-2 matches, text → mixed | Topics with one, text → mixed | Possible difference in matches | Possible difference in topics |
| --- | ---: | ---: | ---: | ---: |
| All 100 | 464 → 420 | 25 → 23 | −294 to +474 | −8 to +6 |
| Five, reserve fifth slot | 57 → 44 | 19 → 16 | −15 to +6 | −4 to +8 |
| Five, same ordering | 55 → 56 | 20 → 20 | +1 | 0 |

Every difference is mixed minus text. Ranges allow every consistent completion of the missing binary grades. A shared unjudged paper has one underlying grade in both lists. In the full pool there were 824 ungraded text pairs and 1,092 mixed pairs. Counting grade 1 as well gives 740 → 660 known matches and 29 → 29 topics.

**Where did the one extra match come from?** With the [common ordering](ordering.md) only three of 155 slots differed in membership. All six papers exchanged had grades. Ten ungraded pairs per arm were shared. A post-score replay [removing the text tail before adding references](slot_audit.py) showed that dropping the tail alone changed two slots with no net gain. The single reference that reached five earned the extra match on a topic already covered. Each arm had 16 paper-level trial ID mentions and one repeated trial ID within a topic. Matching a trial ID cannot establish shared participants, and missing IDs leave overlap unresolved.

**Where would another judgment help?** Forcing the fifth slot leaves 14 topic-paper pairs across 11 topics that could affect which method covers more topics. With one common ordering, no missing grade could break the tie in coverage. Spend review time on the forced-slot comparison only if that policy is still of interest. The [existing planner](../question-search/transfer-review.md) needs at most 14 judgments to settle a strict advantage, and sometimes all 14 are necessary. If unknowns independently have a 10% chance of a definite match, optimal expected reviews are 8.92 versus 10.90 choosing uniformly among active pairs. At 50% they are 9.35 versus 10.16. These rates are scenarios, not measured frequencies.

**Coverage.** The current lab snapshot supplied 351,419 records with at least one anchor after filters, including a publication-year cutoff and exclusion of 41,836 previously judged PMIDs. Across the 40 topics, 635 distinct top seeds cited 6,087 distinct papers, of which 5,305 were eligible. The test used exact terms, outgoing citations and structured treatment questions. A new study should split by underlying trial as well as date, use free-text summaries and judge a random sample of displaced and newly retrieved papers. The missing labels may differ systematically by retrieval method.

The full private replay on the data host took 325 seconds, including 304 seconds to filter and score text and 19.7 seconds for the reference lookup. An independent run returned identical lists for both budgets. This is one measurement under shared machine load.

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

The separate exploratory audit uses the same ordering on just the first 80 text results. Keep the original output unchanged.

```sh
mkdir -m 700 "$D/ablation"
cp "$D/topics.xml" "$D/ablation/"
python research/search-expansion/slot_audit.py "$D" --truncate "$D/ablation"
python research/search-expansion/ordering.py "$DB" "$D/ablation"
cp "$D/ablation/five.json" "$D/first80.json"
python research/search-expansion/slot_audit.py "$D" | diff - research/search-expansion/audit.json
```
