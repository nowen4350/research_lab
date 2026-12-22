# Can a reviewer recover hidden inputs?

The [precommitted test](input-protocol.md) did **not** meet its criterion. Looking at other products in the same industry helped. Smoothing their input frequencies with a global prior found only one additional recorded input in 240 slots. The loss difference against the industry baseline is uncertain.

## Results

Fit on 126 output products and predict 48 held-out products across 17 four-digit industries. The target is a recorded input flow, property and unit group. Hold all processes for a reference output together, keeping one process per output by ID. The [freeze commit](https://github.com/nowen4350/research_lab/commit/15cc8d1) includes the prediction digest. The inventory had already been used for [coverage and one pipe example](../material-paths/recipes.md).

| Forecast | Summed squared loss per product ↓ | Hits in 240 slots | Recall of 539 inputs | Leads at probability ≥ 0.5 | Precision there | Products with no such lead |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Global frequencies | 8.307 | 66 | 12.2% | 48 | 56.3% | 0 |
| Industry frequencies | 6.825 | 101 | 18.7% | 271 | 55.4% | 5 |
| Industry with weight 4 on global | 6.415 | 102 | 18.9% | 112 | 66.1% | 12 |
| Weight 1 | 6.525 | 101 | 18.7% | 216 | 51.4% | 11 |
| Weight 16 | 6.949 | 103 | 19.1% | 29 | 75.9% | 19 |

For each input, if `c` of `n` industry peers list it, the main prediction is `(c + 4p) / (n + 4)` with global training frequency `p`. This closed form requires no sampler. It shares statistical strength but cannot propose a new input. The inputs can coexist. For example, melting and transporting a product can require several kinds of energy.

- The paired loss difference was −1.89 versus global (95% interval −3.79 to −0.52) and −0.41 versus industry (−1.26 to +0.34). Both upper endpoints had to be negative. Resample test industries 2,000 times with predictions fixed. This leaves the training split and inventory assumptions fixed.
- None of 199 permutations of training lists matched the main loss. The mean shuffled loss was 8.786. Among the 31 held-out lists without an exact training duplicate, losses were 9.400 global, 8.430 industry and 7.829 pooled.
- Only four held-out outputs were in subsector 334. There the industry baseline scored 14.008, ahead of pooling at 15.209. This small group includes office equipment. It cannot validate a model of chip fabrication.
- The lowest forecast bin averaged 1.47% against 0.98% recorded over 19,435 predictions. The highest bin had only four predictions. See the [full results](inputs-results.json) for calibration, sensitivities and the two denominators.

## What stays hidden

Of 539 recorded links, 98 were outside the training vocabulary of 418 triples. The loss omits those triples for every method. Counting each as a missed positive would add 98/48 to every loss. Recall includes all 539. Of the other 441, the pooled shortlist missed 339. A process with no record of an input can still use it. Related products can share a documentation template.

The [walk tool](product_graph.py) keeps the published inputs separate from statistical leads. On [USLCI](../../data/collections/uslci-v1.json), its inventory layer has 2,749 typed nodes. There are 5,194 distinct process-to-input relationships and 1,341 output-to-candidate-process relationships, plus four manually reviewed category mappings. Repeated exchange lines collapse to one typed relationship, which explains the difference from the earlier [exchange counts](../material-paths/recipes.md). Products are keyed by flow, property and unit group. Alternative reference processes are candidates. The graph neither sums them nor infers quantities from proximity.

**Next test.** Mask one entire product family in an independently authored inventory. Compare industry frequencies with a parts catalog that can introduce previously unseen inputs. Keep the same five-slot budget. Score unseen-link recall separately. Reject proposed amounts that violate a measured unit balance and charge abstentions as unused slots. No measured capacity constraints were available for the present split.

[Replay commands](README.md#replay) · [SQL](inputs.sql) · [Scoring](hidden_inputs.py) · [Inventory graph](inventory.sql)
