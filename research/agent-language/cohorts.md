# What does “could share” mean?

The same number can be a reported count, a consequence of assumptions, or a guess about people. Try these statements from the repository root with the standard library alone.

```bash
python3 research/agent-language cohort \
  'By primary site alone, the analysis cohorts in PMID 42583118 and PMID 39772829 could share exactly 53 participants.'
python3 research/agent-language cohort \
  'The analysis cohorts in PMID 42583118 and PMID 39772829 share exactly 53 participants.'
```

The first returns **supported, conditional** with a compatible interval of 0 to 56. The second returns **abstain, observed**. The checker has no linkage records. Replacing the second PMID in the first sentence with 39532185 changes the upper bound to 35 and the verdict to **contradicted**. The [article comparison](../early-warning/cohorts.md) explains why the number 53 and these particular papers matter.

## Two windows in one study

[Guo and colleagues](https://academic.oup.com/oncolo/article/31/12/oyag455/9097117) studied 48 people after resection. They report ctDNA testing in 26 during the postoperative window and 47 during surveillance. The [abstract](https://pubmed.ncbi.nlm.nih.gov/43053293/) uses before day 90 and from day 90, respectively. The windows refer to testing times. One person can contribute to both.

| Group whose tests were counted | People tested | With subsequent or recorded relapse |
| --- | ---: | ---: |
| Either time, full analysis | 48 | 26 |
| Postoperative | 26 | 12 |
| Surveillance | 47 | 25 |

If both groups are subsets of the same 48, **at least 25 and at most 26** people appear in both. Adding the two sizes gives 73 memberships. At most 48 people can fill them. Even if every early participant returned for surveillance, the overlap cannot exceed 26.

The report specifies at least one adjuvant result for inclusion. If every included person's qualifying test is counted in at least one of those windows, the union is exactly 48, so the overlap is **25**. This last step uses a coverage premise. Counting positive tests or treating the window groups as independent samples would answer a different question.

```bash
python3 research/agent-language cohort \
  'Within PMID 43053293, the postoperative and surveillance cohorts must share at least 25 people.'
python3 research/agent-language cohort \
  'Assuming full coverage within PMID 43053293, the postoperative and surveillance cohorts must share exactly 25 people.'
python3 research/agent-language cohort \
  'In the postoperative cohort, PMID 43053293 reported 12 of 26 people in the relapse category.'
```

Try changing *postoperative* to *surveillance* in the third sentence. A count that belongs to the wrong window is contradicted if we have a different value for that window. A missing table calls for abstention.

## Scope and semantics

[Six reviewed tables](../early-warning/cohorts.json) name the source, cohort, count categories, denominator and locator. The four `analysis` cohorts refer to each report's defined analysis population. STAMP uses the 89-person biomarker cohort, a subset of the 101 randomized participants. Explicit count assertions require a reported value. When a cell was inferred from eligibility or subtraction the checker declines to attribute that cell to the paper.

- For **different reports**, assume distinct people within each cohort and consistent, exclusive labels. With no other constraints the compatible overlap ranges from zero to the sum of the smaller count in each matching category. [Lean and Prolog](../early-warning/#reproduce-the-checks) check the bound and the two allocations of interest.
- For **two windows in the same report**, the checker uses a documented common parent for Guo's two groups. For sizes `a` and `b` inside `N` the range is `max(0, a + b − N)` through `min(a, b)`. Assuming full coverage fixes the union and the overlap. The checker has no general rule that two groups from one publication have a common parent.
- A claim with *could* asks whether at least one count in the interval fits. *Must* asks whether every count fits. *Could not* asks whether none fit. *Exactly*, *at least* and *at most* refer to integer counts. A bare assertion or denial of actual sharing lacks a witness. An explicit assumption remains an assumption.
- [The parser](cohort_claims.py) accepts a small set of complete sentences with numeric IDs. An unsupported sentence, ambiguous author or missing comparison premise leads to abstention. It checks the transcribed tables. It cannot certify a transcription, identify participants or establish whether papers are independent.

[The test plan](cohort-protocol.md) sets the target. [The results](cohort-results.md) show how changing the wording affected 20 new pairs. The examples above were used during development.
