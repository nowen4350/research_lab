# What would one more grant change?

**The archive cannot answer this by ranking dollars per publication.** It records funded work. It lacks the eligible people who were passed over, the assignment rule and their subsequent outcomes. A second problem is that a paper may name several projects. A single project's obligations can then appear many times in a join. See the [observed scale of that problem](README.md#follow-the-dollars-once).

Consider one specific decision. A program has money for one more grant of the same size as the others. It can draw at random among the eligible finalists. What is the expected change in the number of investigators with at least one indexed paper in the following three years?

## Where a comparison exists

In [New Zealand's Explorer Grant trial](https://doi.org/10.1093/scipol/scae045), peer review determined eligibility and a lottery allocated awards among finalists when funds ran short. The authors followed 88 researchers for an average of 3.8 years. The estimated publication rate ratio was 0.95 with a 95% credible interval of 0.67–1.39. For citations it was 1.06 (0.79–1.43). Both intervals include meaningful gains and losses. These are rate ratios for that program. They do not measure the three-year probability above or the return to a US R01.

Several design details matter. The probability of funding varied by year. Some years had no unfunded finalists. Some people entered more than once. The paper reports an analysis restricted to consenting researchers and separately tracks research employment. At the end of 2021, 83 were confirmed to be working in research. The [authors' code and data statement](https://github.com/agbarnett/hrc_trial) explain that consent prevents releasing the participant data. The aggregate estimates above are published results. We could not replay them, measure substitution from other funders or check balance in the applicant records.

A [Swiss Stage 1 registered report](https://zenodo.org/records/23189200) describes 497 proposals that entered lotteries in 2019–23. It specifies a study. That release supplies no applicant-level outcome comparison. For NIH alternatives, see the [near-threshold work and its limitations](README.md#can-this-tell-us-where-to-invest).

## A test to run if reusable records become available

Use first eligible entries and retain everyone in follow-up, including researchers who leave. Within lottery block `b` let `Z` denote the initial randomized offer and `Y` the indicator for an indexed publication. Search independently of acknowledgments, using the same procedure for both arms. Compare mean outcomes within each draw with both winners and nonwinners. Weight the blocks by the share of the target finalists they represent.

$$
\widehat\tau = \sum_b w_b\left(\bar Y_{b,Z=1}-\bar Y_{b,Z=0}\right),\quad
\sum_b w_b=1.
$$

This estimates the effect of an offer under the draw conditions. Extending it to an extra slot assumes that an extra winner would not change outcomes for other applicants and that the next pool resembles the study pool. Neither a new selection rule nor an expansion to lower-rated proposals follows from a result at this margin.

- Verify eligibility, allocation probabilities and dates. Compare prior output, career stage, other active funding and linkage rates by arm. Keep all-funded rounds out of the contrast.
- Track replacement funding and later offers as outcomes. Conditioning on who obtained another award after the draw could break randomization. Track employment and publication separately.
- Bound missing outcomes. With `s` verified successes, `m` unresolved observations and `n` assigned in one arm, its rate lies between `s/n` and `(s+m)/n`. Subtract opposite ends across arms, then apply the same weights. Account for sampling uncertainty separately using the actual draws.
- Record coauthors, shared projects and other sources of spillover. Predefine whose outcomes are valued. Where several finalists contribute to the same paper, the number of publishing investigators can rise without creating another distinct publication.

A policy comparison would also require the incremental cost, the value of each outcome and the benefit of the alternative use of the budget. This archive alone supports an audit of records. It cannot identify which program deserves the next dollar.

## Search record

The local PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` returned two abstract hits for `"Explorer Grant"`, including [a survey of applicants](https://pubmed.ncbi.nlm.nih.gov/32025338/). The exact title phrase `"The impact of winning funding"` returned none. A targeted search at the journal and the linked repository supplied the trial and its reuse conditions. The [other design searches](README.md#replay) and the Swiss protocol are leads for future data, with no claim of exhaustive coverage.
