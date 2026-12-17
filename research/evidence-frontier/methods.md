# Evidence selection and study value

## Read a paper, check the brief or stop

A medical decision requires a set of feasible actions $A(x)$ for the particular case $x$, a distribution over unknowns $\theta$, a utility $U$ and the evidence already available $D$. With no more queries the model's value is

$$S(D,x)=\max_{a\in A(x)}E[U(a,\theta,x)\mid D,x].$$

For a source $q$ with possible answer $Y$ and cost $c_q$, one-step net value is

$$E_{Y\mid D,x,q}[S(D\cup\{(q,Y)\},x)]-S(D,x)-c_q.$$

The formula for multiple queries replaces the first $S$ by [the best continuation](../value-of-information/). Reading time, availability and prerequisites constrain which queries can be chosen. A lookup may change which papers are found even if the lookup earns no immediate reward. This is one reason to compare with a sequential policy. See the [ISPOR introduction](https://pubmed.ncbi.nlm.nih.gov/32113617/) and [analytical methods](https://pubmed.ncbi.nlm.nih.gov/32197720/).

**Search proxy.** [replay.py](replay.py) replaces clinical utility with the best assessor grade so far, on an invented scale of 0, 0.25 and 1. Expected gain from one read is the probability-weighted positive part of the next grade's payoff minus the best payoff. The [protocol](protocol.md) fixes prices and feature choices. A smoothed three-grade distribution backs off to less specific features. Adding one neighboring grade to four prior votes is an exploratory dependence rule. A shared reference can signify a disagreement.

**Cost of context.** [context_value.py](context_value.py) uses a different model. Each training topic supplies possible reading paths. The observed history is a sequence of grades plus the time when the extra field was fetched. Backward induction compares stop, read and fetch. On test cases only selected grades are revealed. Buying context first for one time unit scored 0.568 mean net utility and matched 28 of 40 cases. The empirical planner scored 0.541 and matched 26. More complex decisions can overfit an 80-topic training set.

## From raw text to a traceable graph

1. [cohort.sql](cohort.sql) tags PubMed titles from 1980–2026 for breast imaging, biliary malignancy, gastric cancer with Helicobacter, or value of information. The 59,290 unique hits are broad search results. Each paper can match multiple topics. The full snapshot contains 41,559,710 live records, including 29,746,049 with abstracts.
2. [corpus.py](corpus.py) requests additional papers referenced by at least two distinct screen hits in one topic, plus registry result and derived links for analysis. The local extract had 60,010 of 60,867 requested additional PMIDs. [retrieval.py](retrieval.py) only admits a neighbor to the search **through the citation rule**. A label in the registry cannot put a paper into the ranked pool.
3. Rank title and abstract terms by BM25 with $k_1=1.2$, $b=0.75$. Both lexical arms share document frequencies from the expanded topic pool. Exclude records tagged as retracted publications, retractions or published errata from rankings. Rerank the first 100 using 60% normalized BM25, 22% context term coverage, 12% outcome mention and 6% trial indexing. Context is a soft signal. A term can be negated, refer to a control group or describe planned work.
4. [audit.py](audit.py) follows trial numbers out of the first ten records. For a suggested follow-up to the first hit, both texts must name the same trial and only one alternative may have a numeric outcome signal in a results section. The rule checks words, sentence boundaries, numbers and future tense. It cannot determine which number belongs to a comparison. Results D5 and B3 are reviewed examples. The graph step occurs after retrieval and does not contribute to the reported top-five scores.
5. [cohorts.py](cohorts.py) separately checks pairs tagged as randomized trials within a title screen for a shared month and year, a shared number and a later follow-up cue. These clues have many meanings. The [review notes](cohort_review.csv) flag 14 plausible same-study relationships and three mismatches among 17 pairs. A protocol, a molecular subset and an updated outcome require different interpretations. No records are merged. This rule was developed after inspecting the Fujian pair and has no independent accuracy estimate.

### Three evaluation samples

- The [19 known questions](questions.json) use hand-selected target reports. Top-five counts were 13, 14 and 16. Context cues were designed with these examples in mind. A spelling fix to ultrasound after inspecting the results left those counts unchanged.
- [registry.py](registry.py) found 626 randomized interventional registrations. Use their brief titles and primary outcomes, removing trial numbers and the listed acronym. Exclude registrations referencing a panel target through a result or derived link. Among 49 with a `RESULT` PMID the three top-five counts were 13, 17 and 21. **Do not use those links as truth.** Across the full registry pull 138 of 211 such pairs predated the recorded start year. In the 14 questions with a `RESULT` reference naming the registration in the paper, counts were 7, 7 and 10. Including `DERIVED` under the same text condition gave 66, 77 and 84 of 160. These signals can be dependent, and a paper can be a secondary report. See [an analysis of linkage errors](https://pubmed.ncbi.nlm.nih.gov/23304310/) and [the reporting audit](https://pubmed.ncbi.nlm.nih.gov/35362331/).
- NIST provides independent relevance judgments for [2017](https://trec.nist.gov/data/precmed2017.html), [2018](https://trec.nist.gov/data/precmed2018.html) and [2019](https://trec.nist.gov/data/precmed2019.html). Of 41,836 numeric PMIDs we found 40,119. The test set retained 18,183 of 18,316 judgments. We removed 5,213 overlapping training judgments before fitting. Biomedical terminology changes and indexing revisions can affect a retrospective replay. Grade 2 can include animal evidence under the [track definition](https://pmc.ncbi.nlm.nih.gov/articles/PMC8629155/).

For a terminology failure see [recovery.py](recovery.py). Test case 24 returned a [chemistry paper](https://pubmed.ncbi.nlm.nih.gov/23368957/) first. After seeing the failure, preferentially matching the gene and a broader anatomical description moved [a pathology study](https://pubmed.ncbi.nlm.nih.gov/27020207/) from rank 178 to 4. The position is a candidate clue. An exact variant match remains unresolved.

## Where to pay for full text

[full_text.py](full_text.py) uses [Evidence Inference 2.0](https://evidence-inference.ebm-nlp.com/download/), from [Lehman et al.](https://aclanthology.org/N19-1371/) and [DeYoung et al.](https://arxiv.org/abs/2005.04177). See [the follow-up design](additional-tests.md). The application assumes a trial has been identified. A question names an intervention, comparator and outcome. The authored prompts may reuse article wording and are easier to match than independently written questions.

We retained 12,471 questions with accepted evidence after excluding flagged prompts. Eighty-five lacked a matched usable PubMed abstract. The official splits gave 9,949 training, 1,223 validation and 1,214 test prompts, with disjoint articles. Validation was set aside. No full text or labels are used as ranking features. At 25% capacity, the lowest outcome overlap had 88.1% precision for the specified location indicator and 44.6% recall. Resampling complete test articles 2,000 times gave a descriptive 95% interval of 34.4 to 43.4 percentage points over random and −1.9 to +6.0 points over the fitted model. These intervals are conditional on this training set. A sensitivity check with one prompt per article found 69 of 83 selections versus 41.25 expected at random.

## One trial can change a decision without supplying a universal score

[decision.py](decision.py) illustrates the value of a study with the precision of [DENSE](https://pubmed.ncbi.nlm.nih.gov/31774954/). Define benefit as fewer interval diagnoses over two years per 1,000 invitations. The alternative to an invitation scores zero. The invitation scores $m-b$ for a mean benefit $m$ and a hypothetical burden $b$ in the same units. Burden represents how a decision maker might weigh harms and resources. There is no measured conversion to mortality or quality-adjusted survival.

Under a fictional normal prior with mean 1.5 and SD 1.5, use a symmetric likelihood with standard error $(3.7-1.0)/3.92$ from the reported confidence limits. Before observing the result, posterior mean $M$ is normal with mean $\mu$ and SD $\sigma^2/\sqrt{\sigma^2+s^2}$. The expected value of sample information before study costs is

$$E[\max(0,M-b)]-\max(0,\mu-b).$$

At $b=2$ this equals 0.330. Observing the reported 2.5 gives a posterior mean of 2.326 and a conditional gain from switching of 0.326. At $b=0.5$ the model favors an invitation both before and after the result, so the conditional gain is zero. These are illustrative comparisons under the stated preferences.

## How much evidence to share

[borrowing.py](borrowing.py) predicts one reported log hazard ratio at a time from [six selected estimates](effects.csv). Orient every comparison to eradication versus control and approximate the log standard error by $\log(U/L)/3.92$. Studies of a later gastric cancer after resection include [2008](https://pubmed.ncbi.nlm.nih.gov/18675689/), [2018](https://pubmed.ncbi.nlm.nih.gov/29562147/) and [a second 2018 report](https://pubmed.ncbi.nlm.nih.gov/29800546/) with a reversed, adjusted comparison. First-cancer studies include [family history](https://pubmed.ncbi.nlm.nih.gov/31995688/), [Fujian follow-up](https://pubmed.ncbi.nlm.nih.gov/35364066/) and a [cluster-randomized community study](https://pubmed.ncbi.nlm.nih.gov/39079993/). The [early Fujian report](https://pubmed.ncbi.nlm.nih.gov/14722144/) shares participants with the later one.

Conditional on group mean $\mu_g$ and between-study SD $\tau$, observations have variance $s_i^2+\tau^2$. The two group means have zero-centered normal priors with SD 0.7. Partial sharing gives them correlation 0.5. The separate model fits each group alone. The exchangeable model uses one mean, and the fixed-effect model also sets $\tau=0$. The prior-only model uses no other results. For random effects, integrate a half-normal prior of scale 0.35 with 240 midpoint steps. A held-out paper contributes its standard error to the prediction, never its observed effect. Score the reported log HR under that predictive distribution.

Summed log scores were −3.19 within groups, −3.28 with partial sharing, −4.34 exchangeable, −6.44 prior alone and −9.95 fixed. Increasing the heterogeneity prior scale to 0.70 puts partial sharing ahead of separate fits. Removing the community trial puts the fixed effect first. The reports vary in population, follow-up, estimand and design. This exercise cannot rank treatment choices and is not a systematic review.

## What can be projected?

[frontier.py](frontier.py) uses five-year counts per million titled records to reduce the effect of changing PubMed volume. Compare a constant rate with extending the previous ten years' slope, floored at zero. With a December 2026 origin and a 2025 data cutoff, each forecast spans the horizon plus one year. Backtests use overlapping origins beginning in 1994. Error is the sum of absolute rate errors divided by summed actual rates. At the same eleven origins through 2004 for every horizon, the constant method still wins. Publication rates change with indexing and the definition of the screen. They cannot project clinical benefits. Registry dates are estimates of primary completion, which can change independently of publication.
