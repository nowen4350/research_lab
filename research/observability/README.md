# Which extra observation changes the answer?

[Choosing a measurement](graph.md) turns the industrial balance into an executable probability model.

In the synthetic example, [price and measurement error together](graph.md#when-price-and-error-change-together) reverse the first choice even when neither change does so alone. Run `just verify-observation-costs` with Git inputs and `just verify-proofs` for the conditional result.

Run `python -m pytest -q research/observability` for the focused checks. [Full replay](#replay) uses private cached inputs. Each comparison answers a different question about observing a system.

## Industry labels from two sources

In the [original air experiment](../company-evidence/air.md), chemical lists absent from training were difficult to classify. We revisited those same 2024 labels. The [exploratory comparison](portfolios.py) uses the same five group folds, adding [earlier patent applications](../material-paths/history.md). The outcome is a reporting ID's broad primary industry. No process or supplier link was verified.

| Positive air lists | Matched / eligible | Groups | Air correct | Patent volume | Top subclass | Shuffled subclass |
|---|---:|---:|---:|---:|---:|---:|
| All | 1,374 / 13,601 | 342 | 465 | 97 | 417 | 249 |
| Unseen combinations | 360 / 3,487 | 143 | 96 | 22 | 121 | 58 |

For unfamiliar combinations the patent rule improved accuracy by 6.9 percentage points, with a 95% group bootstrap interval of −2.5 to +16.1. Across all matches it lost 3.5 points (−15.5 to +6.6). Weighting groups equally gives +1.9 and +4.3 points respectively. These sensitivity checks were added after looking. Neither interval establishes a gain. Keep the air baseline and require an independent replication before switching on unfamiliar lists.

We required one distinct nonempty normalized US parent name per linked manufacturing group. We matched it exactly to the first applicant after punctuation, Unicode and case normalization. We counted applications in 2021–23 shards with first publication before 2024 and a valid first CPC subclass. Each group inherits its modal subclass. Volume bins double in width from one. For each feature predict the most frequent training industry among matched IDs with that feature, falling back to the original air prediction if absent. Ties use the lowest code. Shuffle subclasses once across groups within volume bins before refitting. The [aggregate scores](portfolios.json) use 1,000 resamples with fixed predictions.

Matching covers about a tenth of positive IDs. Parent names can collide, classifications can be revised and a parent can operate in several industries. Unmatched IDs abstain from this comparison. The air grouping joins shared registry IDs and normalized company names. Its ASCII normalization differs from the patent join. Unrecognized aliases and ownership changes may cross folds. An audited later cohort, a within-industry control and Canadian replication remain open.

## Regional nighttime light

We used the [province summary and mask documentation](https://github.com/MZqk/nightlights-china/tree/5fbdd497e2b6b6afb1445ede92bbe118ab831ecb) derived from VIIRS. The publisher uses different valid pixels for each pair of years. Consequently multiplying annual ratios can disagree with the direct comparison even when there is no underlying change in the definition of light.

Across all 34 regional units in the mirror, all ten pairs from 2021–25 were present. The median absolute difference between chained and direct 2021–25 total radiance growth was **0.1101 percentage points**. The largest was 1.3634 points, one exceeded one point and no sign reversed. Use direct comparisons when possible. Pair consistency alone says nothing about output. The national statistics yearbook host was unreachable from the compute server. We lack aligned production, service, weather and power series. The three percent forecast threshold remains untested.

## Aluminum accounting

The [USGS definition, aluminum footnote 2](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf#page=45) includes primary production in apparent consumption. [Undoing the identity](metal.py) subtracts recovery from old scrap and net imports of crude and semi-fabricated products, then adds the change in reported industry and US LME warehouse stocks. We need 2021 for starting stocks.

| Year | Published primary | Ignoring stocks | Including stocks |
|---|---:|---:|---:|
| 2022 | 861 | 740 | 860 |
| 2023 | 750 | 990 | 756 |
| 2024 | 676 | 790 | 671 |
| 2025 estimate | 660 | 590 | 692 |

In [thousand metric tons](metal.json), mean absolute discrepancy falls from 136.25 to 11. The remaining 2025 gap of 32 needs reconciliation with rounding, stock coverage and estimates. Counting this reconstructed series as independent evidence would leak the target.

## The value of a measurement can reverse

In the [finite balance](../company-evidence/balance.py), assign equal probability to each feasible state, choose an integer order from 0 through 10, and pay absolute deviation from output. [Enumeration](signals.py) minimizes expected loss within each measurement outcome. Each measurement is exact and has equal cost. The values below exclude the common cost.

| Known | States | No new information | Measure grid load | Measure other demand | Measure domestic use |
|---|---:|---:|---:|---:|---:|
| Exports 6, imports 1 | 270 | 1.333 | 0.800 | 1.333 | 0.667 |
| Also grid emissions 32 | 12 | 1.083 | 1.083 | 0 | 0.583 |

After observing emissions, measuring other demand is worth up to 1.083 loss units. Previously it was worth zero. This follows from invented bounds on grid intensity and demand. It is sensitive to the prior.

[ResearchLab.projection_unchanged_iff](../../proofs/ResearchLab/Projection.lean) proves that the possible outputs stay identical exactly when every originally feasible state has a compatible replacement with the same output. It assumes predicates on states and a deterministic output map, with arbitrary units. It makes no probability claim. Recheck with `just verify-proofs`.

## Imaging demand and service capacity

The [frozen comparison](imaging-protocol.md) used the [CMS geography table](../../data/collections/health.md), all ages, state rows for 50 states and DC, with equal weights. Starting with the 2014 imaging events per thousand beneficiaries, compare compounded scenarios to 2024. The [prediction digest](imaging.sha256) was committed in bbaf4e7 before scoring.

| Annual change | Mean absolute error per thousand | States or DC beating persistence |
|---|---:|---:|
| Flat | 453.69 | 0 |
| −2% | 1,147.93 | 0 |
| −1% | 815.93 | 0 |
| +1% | 152.62 | 48 |
| +2% | 385.07 | 34 |

The +1% scenario passed the [two criteria](imaging.json). One decade from a revised dataset cannot identify a future growth rate. Billing, population mix and coverage can change. The comparison has no measured AI intervention or waiting times.

In a separate illustrative model, start with 1,000 readings requested annually and compound growth from year one. At 1% growth, raising capacity from 1,000 to 1,300 clears a ten-year backlog of 566.83 reading equivalents. Assume 180 annual follow-ups, capacity 190, and one extra follow-up for every five readings completed above 1,000 each year. The follow-up queue grows from zero to 33.17. With no spillover it stays empty. At 3% growth both queues persist even after expansion. [All twelve scenarios](signals.json) start empty, allow fractional work and conserve requests. We have no basis to equate one reading with one follow-up in cost or patient value.

## Replay

Run `just verify-observability` from the repository root. It compares all four saved JSON outputs. Supply a private root instead of the default `.local` if needed. Use the locked Medicare and minerals databases in `source-cache`, [TRI 2024](../../data/registries/) in `registries`, and [patent shards](../material-paths/history.md) in `patents-history`. For the additional private file, download [the pinned CSV](https://raw.githubusercontent.com/MZqk/nightlights-china/5fbdd497e2b6b6afb1445ede92bbe118ab831ecb/output/province_stats.csv) into `observe/lights.csv`. The script checks its SHA-256. No replay fetches live data.
