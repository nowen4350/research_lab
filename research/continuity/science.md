# AI as a multiplier on a particular capital service

A 65% saving on a task can mean a 5% increase in output. It can also mean no increase. What matters is how much of the constrained resource the task used, what replaces it and what must happen next. The same framework applies to a research instrument, a team processing images, and a maintainer reviewing code. It does not assign a universal factor to a field or an economy.

## Start from a target

Normalize baseline effort and accepted output per budget to one. One stage takes share `s` of the constrained *serial* effort. Automation leaves fraction `r` of that task and adds `h` baseline units of audit, coordination or rework per attempt. Let `q` be relative accepted yield at fixed quality, `k` the share of the available budget spent on adoption, and `c` the capacity of all other required resources in baseline accepted units. In the divisible, stationary case,

`e = 1 − s + sr + h`

`M = min(c, (1−k)q / e)` when `e > 0`.

The more useful formulation for a proposed multiplier `x`, valid even for a free task, requires **both**

- `0 ≤ x ≤ c`
- `x(1+h) − (1−k)q ≤ xs(1−r)`.

This is a capacity comparison at fixed resources. Realized work also needs demand. Count simultaneous work with the parallel ceiling and sequential costs once. Time-share savings on two disjoint serial tasks add. Do not multiply two estimates each measured against the original budget. A yield change can overwhelm the time saving. The adoption charge must be converted to a share of this same budget and horizon, without charging it twice in overhead.

With fixed yield, no adoption charge and a completely free task, **10× requires that task to occupy at least 90% of baseline effort plus any added overhead**. Every other required stage must admit 10×. Conversely, the threshold can be met for work dominated by one removable operation and abundant complementary capacity. A service expansion need not pay for itself. Compare adoption cost to other savings plus margin on incremental accepted units. The [earlier economic treatment](../productive-capacity/capital.md) separates these from capital ownership and rent.

## Instrument physics

The [DOE account](https://science.osti.gov/bes/Highlights/2020/BES-2020-12-f) reports a 65% time reduction in **part** of beam tuning. The [paper](https://pubmed.ncbi.nlm.nih.gov/32281869/) describes a specific optimizer comparison with approximately fourfold acceleration in [one live example](https://arxiv.org/pdf/1909.05963#page=3). Those numbers have different scopes. Neither is an observed multiplier for science output.

Suppose the affected work occupies 20% of available serial time, overhead adds three points, and acceptance is unchanged. Then `e = 0.9` and the ceiling from that resource is 1.111×. If only 5% more experiments can be handled by other equipment, staffing or user slots, the combined ceiling becomes 1.05×. A setting that already has a full downstream queue could realize none of the theoretical throughput gain. Test with operating logs for affected time, other downtime, accepted runs, staff effort and waiting users. Count a larger fraction of productive instrument time separately from a faster route to a publishable result.

## Field biology

In the [Snapshot Serengeti study](https://pubmed.ncbi.nlm.nih.gov/29871948/), the authors estimated coverage at a volunteer accuracy criterion. About 75% of images were empty. Their [calculation](https://arxiv.org/pdf/1703.05830#page=6) used automated handling of that portion plus 97.2% of the remaining quarter for species identification, or 99.3% overall. Counting animals at its own criterion reached 44.55% of the nonempty portion, about 86.1% overall. The empty-image comparison assumed a volunteer accuracy borrowed from identification. Neither percentage measures hours or ecological validity.

Hold yield fixed and give labeling 80% of serial time. Add 1% overhead and audit 2% of automated work at the full manual cost. With a ceiling of ten, these are calculated upper limits for the example budget.

| Baseline time spent on empty images within labeling | Identification | Counting |
| --- | ---: | ---: |
| 75%, equal time per image | 4.32× | 2.99× |
| 25%, faster empty decisions | 4.12× | 1.81× |

For each task use the appropriate automation rate for nonempty images. Weight by **time**, then charge review. Do not multiply the two tasks together. A [separate study on different imagery](https://arxiv.org/pdf/1807.04975#page=9) reported 20.83% top-one error at familiar locations versus 41.08% at held-out locations for one classifier. That is a warning about transfer, not a correction factor for Serengeti. A new survey needs a separate location holdout, expert-checked rare observations, time per category and corrected counts. A good average can hide a lost rare event.

## When one budget shrinks and another grows

A [randomized Swedish service study](https://pubmed.ncbi.nlm.nih.gov/39904652/) provides a stronger test of the accounting. The comparison here concerns staffing counts. In [Table 2](https://consultorsalud.com/wp-content/uploads/2025/02/PIIS258975002400267X.pdf#page=5), 53,043 participants in the assisted group used 61,248 readings and 2,023 consensus meetings. The 52,872 controls used 109,692 and 1,958. The paper reports a 44.2% reduction in reading workload. Total reading minutes and released capacity are different endpoints.

Keep the **control** resource totals as three hypothetical separate budgets. Divide each by the observed per-participant intensity in the assisted arm, rounding down to whole participants.

| Fixed resource | Assisted events | Control events | Participants allowed by that budget alone | Slots needed to cover 52,872 at assisted rates |
| --- | ---: | ---: | ---: | ---: |
| Readings | 61,248 | 109,692 | 94,997 | 61,051 |
| Consensus meetings | 2,023 | 1,958 | 51,338 | 2,017 |
| Recalls | 1,110 | 1,027 | 49,076 | 1,107 |

Even if the reading bottleneck were eliminated, under these artificial budgets the other two bind. This is a **stress test**, not an estimate of a change in national screening capacity. The trial did not fix those budgets or establish that recalls increased in the population. Its interval for the recall ratio included one. Providers can pool staff, meeting duration varies, and the need for further assessment has its own benefits and costs. A [subsequent outcome paper](https://pubmed.ncbi.nlm.nih.gov/41620232/) reported non-inferiority on the prespecified interval cancer endpoint. [The saved abstract](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:41620232%20AND%20SRC:MED&format=json&resultType=core) and first trial share participants. They are not independent replications.

## How to use this in a larger model

An assistant for customer support is closer to an end-to-end measurement. [Brynjolfsson, Li and Raymond](https://arxiv.org/pdf/2304.11771#page=1) estimated an average 15% increase in resolutions per hour around a staggered rollout to 5,172 agents, with heterogeneous effects and a quality caveat for experienced staff. In [our separate coding comparison](software.md) charging changes after review altered the apparent speedup. [Server economics](serving.md) can lower the input bill whether or not any more work ships.

Put a measured service factor only on the stage it describes. For capital of type `j`, start with `Kⱼ` staffed units, a baseline flow of `aⱼ` accepted services per unit and a scenario factor `Mⱼ`. A serial recipe requiring `bⱼ > 0` services per finished unit can use at most `Kⱼ aⱼ Mⱼ / bⱼ` from that stage. Take the minimum across required stages. Pool interchangeable alternatives only if simultaneous use is feasible. A gain in software design can increase the marginal usefulness of idle physical equipment or stop at [a shared supplier](backups.md). For comparing economies, measure the spare complementary services and the ownership of the resulting margin. This work does not identify a US or Chinese aggregate gain.

## Proofs and evidence boundary

[CapitalService](../../proofs/ResearchLab/Economics/CapitalService.lean) proves `frontier`, `feasible`, `strict_gain`, `target`, `faster`, `ceiling`, `free_fails`, `break_even`, `tandem`, `reversal`, `separate`, `investment`, `audit` and `review_budget`. `monotone` and `all_better` reduce a guarantee over a box of parameters to the unfavorable corner when the remaining fraction is at most one. If that corner cannot occur, the sufficient test may be conservative.

[EffectiveCapital](../../proofs/Studies/EffectiveCapital.lean) proves `tenfold`, `accelerator`, `field`, `reads_and_meetings` and `ceilings` for the stated inputs. [Replay](science.py) checks the source denominators and computes the [ratios](science.json). The algebra verifies the ceilings. It cannot verify the chosen 20%, audit rates, fixed quality, disjoint resource budgets or unchanged future case mix. Measure those first. A trial that records the treatment assignment, all labor including revision, machine occupancy and accepted final work on the same cohort could replace the scenarios.
