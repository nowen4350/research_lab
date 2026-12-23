# Export entry and trade breadth in the Harvard Atlas

**Where to start**

- For the [China and US machinery comparison](breadth.md), run `just verify-capital` with Git inputs, `just verify-breadth .local/source-cache` with the Atlas v18 cache and `just verify-proofs` with Lean.
- To investigate alternative suppliers, compare [2,964 partner changes](partners.md), [history and oracle limits](lookback.md) and [a consumer goods test](consumer-results.md).
- To forecast a new export specialization, compare [industry forecasts](forecast.md) with [sharing the distance adjustment](transfer.md).
- For a decision with a budget, start with [ten product leads](leads.md) and [an untrained baseline](threshold.md). Requiring [sustained exports](persistence.md) changes the ordering. [Exporter size](populations.md) and [precision](precision.md) explain why the choice of comparison matters. [External review](review.md) lists the missing evidence.

**Which level of detail should a supply-chain graph use?** US imports under HS92 heading 9021 looked more diversified in 2024 than in 2020 if we grouped artificial joints, hearing aids, pacemakers and five other categories together. At six digits, the average moved the other way. Changing shares of purchases explain the reversal in the detailed average.

This is exploratory. The budget was two years of US imports and five historical export cohorts across the nine headings in [our Comtrade selection](../../data/collections/clinical.md). No model training or held-out test. Values are current USD. The [Atlas releases](../../data/collections/README.md#harvard-atlas) use HS92. Product groupings include some nonmedical uses.

## How much does grouping hide?

[Concentration](concentration.sql) takes positive imports on the US side only. The Herfindahl index (HHI) is the sum of squared trading partner shares, from near zero to one. It is the probability that two independently sampled import dollars come from the same partner. We compare the pooled index with the dollar-weighted average of separate six-digit indices. Pooling can only lower or preserve the index by convexity. The useful checks are the size of the gap and whether the trend changes.

| US imports under 9021 | 2020 | 2024 |
| --- | ---: | ---: |
| Value in billions | 10.436 | 16.397 |
| All products pooled | 0.1077 | 0.0983 |
| Eight products measured separately | 0.2350 | 0.2383 |
| Difference | 0.1273 | 0.1401 |

All 18 heading-year totals agreed to the dollar with the sum of national six-digit imports. We selected 9021 after seeing the largest 2024 gap. [Holding the mix fixed](mix.sql) at 2020 weights gives 0.23169 for 2024. Changes within products contributed −0.00335, then changing the mix added 0.00663. Using final weights also gives a negative within-product change (−0.00299). Artificial joints and hearing aids individually became more concentrated. The mix table shows weighted contributions, not standalone indices.

[Comparing releases](compare.sql) gives $19.109 billion in the [US Comtrade world row](../../data/collections/medical-imports-v1.json) for 9021 versus $16.397 billion in Atlas in 2024. Comtrade reports classification H6. The nine same-numbered headings differ by −25.8% to +4.34% relative to Comtrade. Keep source, revision and flow direction on every edge. The comparison cannot isolate revisions, valuation or reconciliation effects. Partner shares say little about shared factories, ownership, domestic supply or substitutability.

## Can related exports anticipate new specializations?

[Entry](entry.sql) checks 3002, 3004–06, 9018–19, 9021–22 and 9402 at four digits. Revealed comparative advantage (RCA) compares a product’s share of national exports with its share of world exports. Starting in 1999, 2004, 2009, 2014 and 2019, we kept 8,708 country-product-years with RCA in [0,1), observed [Atlas distance](https://atlas.hks.harvard.edu/glossary/) and national exports. Of 8,573 observed five years later, 294 reached RCA ≥ 1. The other 135 starting observations lacked endpoints. Entry may be a return.

Compare each entrant with every nonentrant in the same heading and year. Score a win if the entrant had lower distance to its existing export basket, or separately if it had higher starting RCA. Ties earn half. Distance would be useful for prioritization if it consistently beat starting RCA. After seeing pair counts we also gave each matched entrant equal weight.

| Comparison | Entries matched | Pairs | Distance wins | RCA wins | Equal weight per entrant, distance / RCA |
| --- | ---: | ---: | ---: | ---: | ---: |
| Product and year | 294 | 53,487 | 68.01% | 73.38% | 68.19% / 73.51% |
| Also same 0.1 RCA band | 275 | 13,295 | 56.76% | 42.98% | 49.68% / 50.19% |
| Also same export size band | 218 | 9,890 | 60.83% | 46.17% | 50.73% / 52.16% |

National export bands break at $10 billion and $100 billion. The apparent matched advantage depends on giving more influence to entrants with many comparisons. Tightening the target to $1 million or more in endpoint exports leaves 134 matched entrants out of 199 (50.09% vs 63.26% at equal weight). Requiring RCA ≥ 1 in years four and five instead leaves 103 matched out of 151 among 8,496 observed (52.55% vs 60.30%).

The same countries recur, controls repeat and matching changes the population. Pair counts overstate independent evidence. This retrospective release cannot establish what was available in real time or whether distance adds value in a combined model. Next, freeze a baseline with RCA, size and recent growth, then compare adding distance on genuinely unseen years with country-level uncertainty. Separately, check the 9021 pattern in a single consistent customs classification at finer resolution.

Literature discovery used the local abstract index (PubMed `full-pubmed26n1767-e21942ab6af869c6`, arXiv `reading-04566c8439fd6f69`, three hits, two requested) with `python -m papers search '"product space" "comparative advantage"' --scope abstract --limit 2` ([one lead](https://arxiv.org/abs/2203.16316)). The numerical results use only the locked tables.

## Replay

For the study suite, run `just verify-atlas-studies` with the locked environment and both Atlas core and bilateral databases cached. It checks twelve sets of point estimates and eleven aggregate files offline. It excludes the [long refit](forecast.md#replay) and the [external review packet](review.md#replay). The SQL queries below can also be run individually.

For the [pinned study release](../../releases/atlas-v1.json), run `just replay atlas-v1 atlas-studies .local/collections` in a full clone. The runner uses the archived code and accepts the same cache directory.

Databases kept elsewhere can be passed as a directory, as in `just verify-atlas-studies /data/collections`. Running a script directly uses `.local/collections` unless `ATLAS_COLLECTIONS` names another directory. Both are opened read-only.

The three published ranking locks identify policies by position, so [the code](product_leads.py) fixes their names and order. Give a new ranking its own lock name and the lock records its policy names.

From the repository root with the cached databases, the first command needs only [atlas-v1](../../data/collections/atlas-v1.json). The others add [bilateral goods](../../data/collections/atlas-bilateral-v1.json) or Comtrade. The locks record SHA-256 for each input.

```sh
just collections sql --collection atlas-v1 < research/export-entry/entry.sql
just collections sql --collection atlas-bilateral-v1 --attach core=atlas-v1 < research/export-entry/concentration.sql
just collections sql --collection atlas-bilateral-v1 < research/export-entry/mix.sql
just collections sql --collection atlas-v1 --attach com=medical-imports-v1 < research/export-entry/compare.sql
```

For missing databases, restore only missing archives from the private bucket before building.

```sh
for group in atlas-v1 atlas-bilateral-v1 medical-imports-v1; do
  just collections restore --collection "$group" && just collections build --collection "$group"
done
```
