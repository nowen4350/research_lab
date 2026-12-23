# Can export breadth tell us who gains from cheaper software?

[Trade study](README.md) · [Production model](../productive-capacity/capital.md) · [Counts](breadth.json) · [Dependencies](../../frontier/knowledge.md)

**The answer changes with what we count.** China exported at least $100 million a year in 460 machinery and electrical product codes throughout 2020–24. The United States reached that threshold in 296. Requiring each code to account for at least 0.1% of its own country's exports in these chapters instead gives **123 for China and 152 for the US**. Neither calculation measures spare domestic production capacity.

This is an exploratory comparison. The countries, industries, dates and thresholds are choices. There is no held-out test, treatment comparison, or estimate of national welfare.

## Scale and composition

The [Harvard Growth Lab Atlas](https://atlas.hks.harvard.edu/data-downloads/) reports [national exports by product](https://doi.org/10.7910/DVN/T4CHWJ). We used HS92 v18, the [classification](https://doi.org/10.7910/DVN/3BAL1O) v12 and the lab's [Atlas lock](../../data/collections/atlas-v1.json). We took CHN and USA as recorded, without combining separate economies. Chapters 84 and 85 include industrial machinery, appliances, electrical equipment and parts. They mix inputs and finished goods. Services and domestic-only output are outside the frame.

For each code, take its **minimum** annual export value across five years. For relative breadth, first divide each annual value by that country's combined exports of chapters 84 and 85 in the same year. Then take the minimum share. Both require the threshold to be met in *each* year. This is a sector composition measure. It uses neither world market share nor revealed comparative advantage.

| Five years ending | China ≥ $100m | US ≥ $100m | China ≥ 0.1% | US ≥ 0.1% |
| --- | ---: | ---: | ---: | ---: |
| 1999 | 59 | 242 | 117 | 126 |
| 2004 | 118 | 249 | 107 | 123 |
| 2009 | 228 | 280 | 106 | 143 |
| 2014 | 367 | 324 | 120 | 157 |
| 2019 | 423 | 308 | 123 | 155 |
| 2024 | 460 | 296 | 123 | 152 |

Values are current USD. Inflation, exchange rates, trade reporting, industry mix and the size of the export sector can all affect comparisons. The apparent crossover in this table does not date a change in physical capability.

## How sensitive is the ranking?

In 2020–24 the US had 742 codes with at least one dollar every year, China 741. At $1 million China led 722 to 721. At $1 billion the counts were 140 and 71. No country leads at **all** positive dollar cutoffs. Grouping into four-digit headings hides the low-end reversal. China then matches or exceeds the US at every positive dollar cutoff, with 124 versus 110 headings at $100 million. A heading can persist while its components change, as in the [earlier aggregation result](README.md#how-much-does-grouping-hide).

The [calculation](breadth.py) checks all distinct positive endpoints in the combined distribution. Counts at or above the cutoff stay constant from just above the previous endpoint through the current endpoint. Beyond the largest endpoint both counts are zero. The endpoint counts in [the record](breadth.json) are a check on dominance. They are neither probabilities nor independent observations.

There are 762 six-digit codes and 133 four-digit headings. The [query](breadth.sql) returned 53,259 of 53,700 possible country, code and year rows in 1995–2024. We require unique keys and nonnegative integer values. All 7,980 four-digit country-year totals reconcile exactly to the detail with absent cells treated as no recorded exports. The two levels share a source.

For 2020–24 the same 742 detail codes have all five years on both sides. Twenty are absent throughout for both. Dropping them leaves all positive-cutoff counts unchanged. Even allowing all 20 to pass on the US side alone, ignoring the group totals, would raise 296 to at most 316. The small gaps at low cutoffs are much less robust. We have no records of supplier identities, ownership, processing trade, imported content, qualification times or unfilled slots in this panel.

## What would identify the gain?

Suppose we knew **more** than the trade table shows. We observe exactly $x$ already committed compatible units. Installed capacity $i$ is unknown but covers $x$. A new line can use the remainder. Let the common number of affordable units rise from $a$ to $b$. In the [fixed recipe model](../productive-capacity/capital.md#when-more-capital-helps) the additional feasible quantity is

$$G(i-x)=\min(b,i-x)-\min(a,i-x).$$

For **every** $x$, the set of possible gains is the full integer interval $[0,b-a]$ when $b\geq a$. To realize gain $g$, choose $i=x+a+g$. Thus even two perfectly observed commitment counts allow either strict ranking if $b>a$ and unobserved capacities can vary freely. This is a statement about the information in the model. There is no conversion here from dollars of exports to units of compatible equipment.

An independent ceiling $U$ changes the result. If $U<x$, the observations conflict. Otherwise the maximum gain is $\min(b-a,\max(0,U-x-a))$ and the minimum remains zero. To establish a strictly positive gain we also need evidence for a sufficiently large lower bound. For example, under a shared increase from four to ten affordable units, observing residual capacity of **5–6** at one line and **8–11** at the other narrows gains to **1–2** and **4–6**. The ranking then survives every pairing of the two intervals.

[Studies.Trade](../../proofs/Studies/Trade.lean) proves `gain_range`, `bounded_gain` and `either_ranking` for integer quantities using [ResearchLab.Capital.gain](../../proofs/ResearchLab/Economics/Capital.lean). Subtraction in Lean saturates at zero. `robust_gain_iff` checks the interval comparison. None of these declarations takes country data as a premise.

## A deliberately fragile application

If we **assume** higher export breadth implies a strictly higher usable capacity ceiling, and the two ceilings straddle some portion of a common funding increase, the price-only model ranks the broader exporter first. Switching from the $100 million rule to the 0.1% rule reverses that answer. We have no independent support for either transfer rule. The [dependency record](../../frontier/lineage/trade.json) marks this premise contested. It is a sensitivity test only.

A discriminating observation would be paired quotes and acceptance calendars for one identical, revision-controlled product at both locations. Record compatible stock, prior commitments, requalification delays, qualified labor and common upstream dependencies. Before seeing deliveries, freeze the cost change and deadline. Compare predicted feasible intervals with independently audited constraints. Check the export proxy against these observations before attempting a country ranking. Repeated investment and relocation would require a separate dynamic model.

## Sources and replay

[Hidalgo and Hausmann](https://arxiv.org/abs/0909.3890) motivate asking what product diversity reveals about capabilities. [Diem et al., abstract](https://arxiv.org/abs/2302.11451) compare firm and sector networks for a Hungarian shock exercise. We use the distinction between levels of aggregation, without importing their effect size. See also the lab's [test of hidden product inputs](../production-graph/inputs.md) and [plant declarations](../domestic-output/epd-materials.md).

Local title search `"building blocks of economic complexity"` in PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, limit four, returned PMID 19549871 and arXiv 0909.3890 for the same work. In arXiv, `"production networks"`, titles ordered by preprint citations, limit six, led to 2302.11451. This misses papers outside the collections and uncited work in the second search. The [download metadata](../../data/collections/atlas-files.json) identify files 13685115, 13685110 and 13438093. No live download is required.

Run `just verify-capital` for fixtures, reported counts and schedule tests. Run `just verify-breadth .local/source-cache` for all twelve comparisons in the verified Atlas cache and `just verify-proofs` for Lean. The script uses the existing [read-only attachment](atlas_data.py) and checks the pinned release identity. The dollar and share counts in [the output](breadth.json) are ordered CHN, USA. Share cutoffs are basis points. Each `usd_upper` entry lets missing years pass the specified dollar test, holding observed years fixed.
