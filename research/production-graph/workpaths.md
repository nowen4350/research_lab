# What changes upstream when an AI helps write code?

**A developer can spend less time on a passing change, use more electricity in total, and eat exactly the same lunch.** Measure the hours, power and food orders separately. Earlier coding already used computers, hosting and electricity.

## One task, three boundaries

For a fixed feature hold the test and release gate, quality follow-up and operation of the shipped code constant. Before assistance count every attempt, reviews, tests, developer machines and existing services. With assistance add model use, including failed calls, and remeasure the rest. Keep platform construction separate from operating flow. Measure the subsequent number of accepted changes before extrapolating to a year.

1. **Labor.** In [Google's trial](taskinputs.md), 46 of 48 and 47 of 48 starters passed tests without and with the tools assigned. Charging all attempts at the recorded clock and requiring the reported overall mean gives a saving of 11.61–24.72 minutes per passing change. One occupied worker per clock and an editable test suite are substantial qualifications. A [separate comparison](taskinputs.md#counterexample-in-active-minutes) on experienced maintainers puts active author time including revisions at 56.20 versus 58.21 minutes per forecast hour. Neither identifies an economy-wide treatment effect.
2. **Food.** [USDA balances](workerfood.md) imply 7.227 oz of wheat per person-day at the national flour mix, including waste. Spread this over eight hours and the first comparison removes about 0.175–0.372 oz from the allocation to one task. If the worker still eats as usual and waste and restocking do not change, physical wheat saved is **zero**. Over longer horizons measure substitution in other jobs, income, consumption, prices and inventory.
3. **Power.** Suppose 60 W of workstation draw stops with active work. At fixed task count, 11.61–24.72 extra Wh per passing change would cancel the respective workstation savings. At zero avoidable watts any positive added consumption raises this two-part bill. Meter all remote use relative to the old workflow. The [six measured GPU workloads](cloudchain.md#a-coding-comparison) run different models and different tasks. The Google trial gives no per-pass calls or energy, and a named cloud deployment does not supply those missing values.

Let t0 and t1 denote hours per accepted task, m the new number of tasks divided by the old number and W the avoidable workstation draw. Total author hours change by a factor m × t1/t0. Additional electricity per new task breaks even at W × (t0/m − t1) Wh, assuming the remaining electricity bill stays fixed. A negative threshold already requires savings elsewhere.

**A plausible increase in volume can reverse the hours result.** Holding the Google trial's bounded time ratios constant, a 10% increase in passes still saves hours. A 26% increase uses more hours throughout those bounds. At 20%, total time could fall 4.66% or rise 7.75%. These are calculations on a chosen volume change. The trial did not measure demand. Dropping the constraint from the pooled mean widens the possible time ratio to 0.7569–0.8996. A 26% increase then has ambiguous sign.

## Read the links

[The graph](workpaths.json) joins the task to possible services and two separate measurements. It loads [26 company and physical links](cloudchain.json) into the same traversal as the [existing product graph](product_graph.py), including its data center designs. Trace Claude Code to Amazon Bedrock, AWS and the reported New Carlisle concrete supplier. This proves neither that the trial used Claude nor that a particular request ran at that site. Two missing links appear separately with the evidence needed. Dates live with each source. The traversal can cross years.

Adding the [US benchmark](inputmap.md) loads 44,274 positive purchase links and 5,080 producing-industry links. Of 402 commodity rows, 399 have positive production in this block. Weights within each of those rows sum to one. They measure a random dollar of reported positive domestic output. The optional group bound applies separately to each commodity. Do not multiply shares across steps. Use the accounting example to test a change in purchases, never to convert wages into tonnes.

A useful warning comes from [a cross-country reconstruction, Table 2](https://arxiv.org/pdf/2612.01820v1#page=10). Matching the comparison edge count in expectation, precision was 1.20% on the truncated Ecuador graph and 0.06% on the Japanese survey graph despite strong ranking by area under the ROC curve. The data sources and missing links differ. This is evidence about matching records. We have not calibrated the probabilities of transactions between these providers.

## Replay

Run `just verify-workpaths` and `just verify-workpaths-data .local`. The latter rechecks the three physical studies, [2017 accounts](inputmap.json) and three [archived paper passages](workpaths-files.json). See the [comparisons](workpaths.py), [tests](test_workpaths.py) and [dependencies](../../frontier/lineage/workpaths.json). The paper was the first of five local matches for the [reconstruction search](inputmap.md#replay) and supplies no model parameter.

```sh
p=research/production-graph/workpaths.py
export PYTHONPATH=.
uv run --locked --offline python "$p" --start 'recipe:without assistant' --to 'land:wheat acres'
uv run --locked --offline python "$p" --start 'recipe:with assistant' --to 'company:Ozinga'
uv run --locked --offline python "$p" --start industry:541511 --to industry:541610 --root .local --group 1/100
uv run --locked --offline python "$p" --hours 8 7 --volume 1.2 --watts 60
```

Each query returns one shortest directed route or reports no recorded route. Omit the destination to list one step. The final command is an illustrative eight-to-seven-hour change. The next test needs a common randomized release cohort recording all energy, occupied hours, rejected attempts and repeat orders. A household response needs separately observed consumption.

[Release workpaths-v1](../../releases/workpaths-v1.json) pins the code and inputs. Run `just replay workpaths-v1 workpaths`, `just replay workpaths-v1 workpaths-data` and `just replay workpaths-v1 knowledge`.
