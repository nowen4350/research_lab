# Could the same 53 patients appear in both reports?

A systematic review could accidentally count one person twice. Even when individual records are unavailable, published totals can sometimes rule out a proposed overlap.

## A citation worth checking

In the [Results of Malla et al. (2026)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/#sec3), the authors say that 53 of the 167 included patients had appeared in a smaller cohort. That sentence points to reference 16. The [Discussion](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/#sec4) mentions a subset relationship with reference 15. Those references describe different populations.

| Report and source of counts | Intrahepatic CCA | Extrahepatic CCA | Gallbladder | Ampullary | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Malla et al., Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/) | 74 | 35 | 30 | 28 | 167 |
| [Ref 15, Yu et al., Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11723488/) | 24 | 12 | 12 | 8 | 56 |
| [Ref 16, Yoo et al., STAMP biomarker cohort](https://pubmed.ncbi.nlm.nih.gov/39532185/) | 0 | 89 | 0 | 0 | 89 |
| [Guo et al., Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC13795885/) | 26 | 22 | 0 | 0 | 48 |

CCA means cholangiocarcinoma. The STAMP row uses the biomarker analysis within the 101 participants randomized. The Guo row provides context for the timing comparison below. It is outside the two candidate references.

**Assumptions.** Each person has one primary site and the reports classify it consistently. The number 53 refers to people in the final analytic cohort. We test the interpretation that the cited study accounts for all 53.

For each site, the number of shared people cannot exceed the smaller of the two counts. Add those four limits. Every whole number from zero to that sum is possible **given just these totals**. To see why, take up to the first site's limit, then allocate what remains to the next sites in order. The sum of the limits guarantees there is enough room.

- Reference 16 allows at most **35** shared patients. Even if every extrahepatic case in the larger study came from STAMP, 18 of the reported 53 would still be unaccounted for.
- Reference 15 allows up to **56**. Exactly 20 different allocations of 53 across the four sites satisfy both sets of counts. These are possible counts, with no probability assigned to them. The counts alone establish neither the identity of the earlier cohort nor the number shared within any testing window.

[Lean proves the bound](Warning.lean) for any list of category limits. [Prolog](warning.pl) and [Python](check.py) independently enumerate the two cases. The inputs were transcribed from the linked papers. The proof cannot validate the transcription or the clinical assumptions.

**Decision for a review.** Flag the reports as potentially dependent. Keep the paper's reference numbers intact. Check the source version, any correction, cohort dates and eligibility definitions before assigning the 53 to a particular paper. If unresolved, show results separately and report sensitivity to overlap. Do not infer patient identities. A citation issue alone says nothing about the validity of the underlying outcome measurements.

## What does an earlier warning mean?

**Try the [cohort checker](../agent-language/cohorts.md)** with the two candidate references above. The same tool shows why at least 25 people must appear in both testing windows in Guo's study and what would make the number exact.

The same number can measure different things. In these postoperative circulating tumor DNA (ctDNA) studies, the time when a scan first looked concerning can differ from the time when a recurrence was confirmed.

| Source | Who contributed to the time estimate? | Endpoint | Reported lead |
| --- | --- | --- | --- |
| [Yu, Results and Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC11723488/#sec16) | 11 of 16 with recurrence had an earlier signal than the first positive scan | First positive imaging | Average 3.5 months |
| [Yu, same cohort](https://pmc.ncbi.nlm.nih.gov/articles/PMC11723488/#sec16) | 15 of 16 with recurrence had a signal before confirmation | Confirmed recurrence | Average 3.7 months |
| [Malla, Results](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/#sec3) | 39 with recurrence and a prior positive signal | Radiographic relapse | Median 3.70 months |
| [Guo, Results](https://pmc.ncbi.nlm.nih.gov/articles/PMC13795885/) | 16 with a positive result and subsequent relapse among 48 in the study | Radiographic relapse | Median 34 days |

Yu and Malla include several cancer types. Only 36 of 56 and 109 of 167, respectively, had CCA. Guo includes only CCA, with 26 relapses in total. The median for 16 does not describe all 26. A later paper's discussion calls Yu's 3.7 months a median. We keep the original report's label, average.

The studies differ in population, sampling and imaging schedules, inclusion in the calculation, time endpoint and summary statistic. These numbers cannot tell us how many months someone gained by acting sooner. The [registry comparison](contrasts.md) looks for evidence on that separate decision.

## Source check

On December 17, 2026, we compared the [full article, supplement and bibliography](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/#appsec1), [PubMed record](https://pubmed.ncbi.nlm.nih.gov/42583118/) and [Crossref entry](https://api.crossref.org/works/10.1016/j.esmogo.2026.100344). Crossref's bibliography also places Yu at 15 and Yoo at 16. The supplementary figures give clinical timelines and sites of recurrence. We found no explicit assignment resolving the discrepancy there, no linked correction in the PubMed record and no update link in the Crossref record. A correction might exist elsewhere. Keep the overlap unassigned.
