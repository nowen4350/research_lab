# Can a research agent check its own claims?

[Agreement with shared evidence](../company-evidence/votes.md) tests how much three deterministic reviewers can tell us about the same proposed company link.

[When should a checker ask for another pass?](tables.md) Compare review queues on human-authored statements.

**66 of 352 apparently unconnected pairs already had evidence of a link.** We found 56 earlier joint citations by widening a PubMed search. We found 15 direct references in Crossref that our PubMed records lacked. Five pairs appeared in both groups. Each count here is of pairs, irrespective of how many papers cited them.

This is a property of a deliberately selected sample. The other 286 pairs remain unresolved. A computer can verify “these records show this citation” or “this search returned zero.” It cannot certify that a person has discovered something nobody else has seen.

[Research question and related languages](../../concepts/research-language.md) · [Search protocol](protocol.md) · [Direct citation check](coverage.md) · [Reading budget](allocation.md)

## Try it offline

**Can two papers share 53 people?** [Try the cohort checker](cohorts.md). It checks counts against their source and time window. In [480 generated statements](cohort-results.md) the checker avoided every false acceptance but missed the target for changed wording. [Try six ways to choose a second reading](escalation.md).

Use Python 3.12–3.14 from the repository root. The two demos need only the standard library.

```bash
python3 research/agent-language demo --claim 'In biliary, paper 201 cited both 11 and 12 in 2022.'
python3 research/agent-language count research/agent-language/overlap.plan
```

The first example checks an invented source. Try changing the year to 2023. The second uses [three invented reports](overlap.plan). The number of distinct people could be **18 to 22** inclusive. Add `All three reports share 2 people.` just before the last instruction to establish exactly 20. The [solver](distinct.py) produces examples of populations at the bounds. It assumes each report counts distinct people and each pairwise count includes anyone present in all three.

## A search in controlled English

The [example program](biliary.plan) specifies the historical search and a separate later observation.

```text
Use biliary papers through 2020.
Consider papers since 2011 with at least 3 citations each.
Exclude direct links and earlier joint citations.
Rank by titles and neighbors.
Keep 20 pairs.
Check joint citations from 2021 through 2025.
Report observed links.
```

- [Compile](plan.py) those exact sentence forms into a plan. Screen names are `biliary`, `breast`, `gastric` and `voi`, defined in [SQL](../evidence-frontier/cohort.sql). Choose `popularity`, `titles`, `neighbors` or `titles and neighbors`. Add `without reusing papers` before the period on the budget line to require distinct papers.
- [Search](pairs.py) only the indicated publication years and earlier references within the screen. Popularity multiplies citation counts. Title and neighbor scores use squared cosine similarity on sets of title tokens or papers previously cited alongside each endpoint. The combined score multiplies those similarities. The number of pairs requested is an upper limit.
- For predictions alone replace the last two lines with `Report candidate pairs.` The parser rejects ranking by future citations, overlapping observation years and unsupported report types. The [claim checker](claims.py) checks the topic, selection, year and both reference IDs in the named source. It accepts only the narrow positive sentence shown in the demo.
- The [replay](pair_study.py) writes all predictions before looking up later witnesses. It uses current metadata split by publication year. Later indexing, corrections and status flags can affect earlier records. No language model was used to rank or score the papers.

## What happened in PubMed?

We asked whether a later article in the same screen would cite both papers. The main replay considered **6,477,533 eligible pairs** across three title screens, with 20 selections per screen per method. Only records with reference PMIDs can reveal a joint citation.

| Screen | History through 2020 with reference PMIDs | Eligible pairs | Pairs cited together in 2021–25 | Later papers with reference PMIDs |
| --- | ---: | ---: | ---: | ---: |
| Biliary terms | 5,745 / 16,189 | 4,505,737 | 151,853 | 5,669 / 8,771 |
| Breast imaging | 5,212 / 21,072 | 1,950,205 | 28,477 | 3,245 / 5,406 |
| Gastric malignancy and Helicobacter | 920 / 2,566 | 21,591 | 1,093 | 576 / 844 |

Each column below counts hits out of 60 selections. The distinct-paper rule is greedy within each list. The last column repeats the ordinary search using 2015 as the cutoff.

| Ranking | Hits in 2021–25 | At least two later sources | Hits without reusing papers | Hits in 2016–20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity | **24** | 14 | **24** | 15 |
| Titles | 17 | 8 | 18 | 16 |
| Neighbors | 21 | 8 | 22 | **21** |
| Titles and neighbors | 21 | 8 | **24** | 20 |

Sampling 20 pairs uniformly in each screen would average **1.98** hits at the primary cutoff. Multiply each screen's observed fraction by 20 and add. Popularity beat the combined score in the main comparison. The earlier cutoff had a different winner. Papers recur across pairs, sources and methods. These results do not establish a general ranking advantage. [Counts for all 48 lists](results.json)

## Three pairs worth examining

All three came from the same combined biliary ranking.

1. **Rank 1 looked unconnected.** The topic search found no later witness. A [2019 case report](https://pmc.ncbi.nlm.nih.gov/articles/PMC6796648/) already cited both papers, PMIDs 27919852 and 28472122, in references 3 and 5. Its title used different language and missed the screen.
2. **Rank 3 was the first hit.** The [2014 study](https://pubmed.ncbi.nlm.nih.gov/24767346/) and [2017 meta-analysis](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0176827) shared 10 title tokens and 18 historical neighbors. For one path, 26942157 cited the study and 7959570. Paper 33262656 cited 7959570 and the meta-analysis. A [2022 review](https://www.frontiersin.org/journals/transplantation/articles/10.3389/frtra.2022.879056/full) cites both endpoints. Reference 7 supplies background, while reference 14 supplies study data in Table 1. These papers are about hepatocellular carcinoma involving the bile duct. A match to biliary terms cannot establish a diagnosis of cholangiocarcinoma.
3. **Rank 19 had a direct link.** Neither PubMed record supplied reference PMIDs. In [Crossref's record for Li et al.](https://api.crossref.org/works/10.1016/j.hbpd.2018.10.001), reference 39 of the [2019 review](https://doi.org/10.1016/j.hbpd.2018.10.001) identifies [Park et al., 2013](https://doi.org/10.1016/j.transproceed.2013.08.056). Title, author, year, page and DOI agree. The DOI match is attributed to Crossref.

## What changes when the search gets wider?

The 480 entries across methods and reuse rules at the 2020 cutoff contain 352 distinct pairs. The [broader PubMed check](scope.json) kept those selections fixed. Of 122 distinct later hits in the screened searches, 26 also had an earlier joint citation elsewhere. Another 15 had a later witness only outside the topic and no earlier one recorded. This leaves **111** with a later joint citation and no earlier one visible in the wider index.

Under that second definition, popularity scored 16/60, titles 21/60, neighbors 21/60 and the combined search 20/60. This comparison changes both the earlier and later observation rules. It does not replace the primary result.

The [Crossref follow-up](direct.json) found direct links for four of those 111, six pairs with no joint witness in either period, and five of the 56 already linked. All 15 came from sources without reference PMIDs. Crossref returned 390 of 398 requested DOI records. Only 301 of the 352 pairs had any DOI references available in a possible citing direction. Among 509 known direct PubMed links between the same endpoint papers with DOIs, Crossref recovered 441. Both databases can miss links and share underlying sources.

## What should an agent verify first?

We set aside the papers used above and tried a rule on a [separate selection from 2015](allocation.md). One check buys one possible citing paper's DOI record, including all its references. An unavailable record costs one check. We fetched all answers for retrospective evaluation. The two orders were fixed before retrieval.

| Checks | Missing reference lists first | Most possible partners first | Uniform selection, expected |
| ---: | ---: | ---: | ---: |
| 20 | 0 | 0 | 0.99 |
| **50** | **3** | **1** | **2.49** |
| 100 | 7 | 5 | 4.97 |
| 181 | 9 | 9 | 9.00 |

All nine matches came from different papers with missing lists. At the preselected budget of 50, a uniformly chosen subset would find at least three matches about 47% of the time. This follows from drawing 50 of 181 records without replacement, nine of which contain a match. The advantage over random at this budget is small. [Results and input digests](allocation.json)

The experiments measure bibliographic links. Testing scientific discovery would require competing explanations that predict different observations, independent review of what the papers say, and evidence withheld from the search. [A proposed experiment](../../concepts/research-language.md#a-test-for-the-language-itself) would separately test whether the language helps.

[Run the analysis and check the outputs](reproduce.md)
