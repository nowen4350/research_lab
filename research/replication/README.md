# Which seven results should a reviewer look up?

[Protocol](protocol.md) · [Forecast digest](commitment.json) · [Results](results.json) · [Exploratory checks](diagnostics.json) · [Reproduce](#reproduce)

**The rule failed its test.** It predicted a saving of 0.480 points for checking the seven comparisons most likely to benefit. On held-out measurements it **cost an extra 0.150** compared with making all 28 decisions immediately. Even free checks would have left it 0.010 behind. Its lead over choosing the most uncertain questions did not extend to random selection.

## What did the reviewer have to predict?

For each of 28 comparisons in [Many Labs 2](https://doi.org/10.1177/2515245918810225), will the magnitude of the correlation in another sample reach 0.10? A false alarm costs two points and a miss costs one. Start with four reported estimates per question. Checking a question buys four more for 0.02 points. A reviewer can check at most seven questions.

These are hypothetical reading costs and real aggregate measurements. Both +0.12 and −0.12 count as crossings. We measure the ability to forecast a noisy statistic. We cannot infer the underlying effect, whether the original claim replicated or how much a new experiment is worth.

## Results on separate sources

Lower total loss is better. Each row averages over **every possible draw** under the [protocol](protocol.md), with one equally weighted decision per comparison. The evaluation pool contains 722 estimates in 48 source groups. The [design](https://github.com/nowen4350/research_lab/commit/3a1e10c0eccb74a17fec6c19ac0751efc54b8881) and [forecast digest](https://github.com/nowen4350/research_lab/commit/035346b79db929bd6c80463d37ca5f2901b1aefe) preceded scoring.

| Rule | Checks | False alarms | Misses | Total loss | Predicted saving | Actual saving |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stop after four per question | 0 | 0.693 | 8.136 | 9.522 | 0 | 0 |
| Random seven | 7 | 0.846 | 7.817 | 9.649 | +0.052 | −0.128 |
| Fixed list from hashed IDs | 7 | 0.864 | 7.583 | 9.452 | +0.074 | +0.070 |
| Most uncertain | 7 | 0.963 | 7.679 | 9.745 | +0.027 | −0.223 |
| Highest predicted value | 7 | 1.292 | 6.949 | 9.672 | +0.480 | −0.150 |
| Buy only above cost | 4.096 | 1.290 | 6.970 | 9.632 | +0.503 | −0.110 |

The value rule trailed random selection by 0.023 points per 28 decisions. It gained 0.018 on the first set of 13 tasks and lost 0.041 on the other 15. Omitting one evaluation source group at a time moved the overall margin from −0.068 to +0.022. That range includes both directions. It is a sensitivity check on this archive. The rule did not meet the threshold for another test unchanged.

## Why a useful-looking check failed

These [diagnostics](diagnose.py) came **after** scoring. Imagine three of the four pilot estimates reached 0.10. Under the model, the chance for the next estimate is 4/6. This is exactly where a miss and a false alarm have equal expected cost. The reviewer says no in a tie. Another three or four crossings in a packet of four will flip the answer to yes.

This situation accounted for **1.764 of 1.921** decision changes under the value rule. Among those switches the model expected 74.7% of the next estimates to cross. The held-out rate was **66.1%**. Switching is worthwhile above 66.7% before paying for the check. The model found places where decisions would change, but overestimated how often the changes would help.

The fixed list happened to win. Of all 1,184,040 possible fixed lists, 219,067 (18.5%) matched or beat it and 294,343 (24.9%) beat stopping. Their mean equals the random rule exactly. Selecting a list on these outcomes would use the answer key.

**Next check.** On a different archive, test whether a model fit to previous calibration errors can predict when new evidence will help. Keep a no-purchase option and score switches separately. This is a small test of [choosing evidence](../../concepts/frontier.md). Shared participants, the guessed grouping of sites, publication selection and differences between source populations all limit transfer.

## How we found the source

On PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, `lab-papers search '"Many Labs 2"' --scope abstract` found four records. These included a [critique of inferences about heterogeneity](https://doi.org/10.1038/s44271-024-00135-z). The original paper was missing from this search. The broader query `'"replication" "Many Labs"'` found 16, including a [preprint about binary verdicts](https://arxiv.org/abs/2604.26268). We verified the source with the [publisher](https://www.psychologicalscience.org/journals/ampps/2515245918810225/) and used the [BEAR compilation](https://github.com/wwiecek/BEAR/blob/68dd24f6066ef0c87597333e6e26f2b7a08e07a3/replications/ManyLabs2.md). The [protocol](protocol.md) gives the grouping rule and counts for all 1,592 rows.

## Reproduce

Run from the repository root. The first command shows the decision rule without any files. The second checks the forecasts, scores and exploratory comparisons with private inputs installed. Both use the Python 3.12–3.14 standard library.

```bash
python3 research/replication/packets.py
just verify-replication
```

**From scratch.** The study input is one pinned table of aggregate statistics, about 52 KiB. The converter uses an isolated `pyreadr` environment. Omit `--download` to use an existing `.local/replication/ManyLabs2.rds`. Existing files are checked before reuse. No paper warehouse, R installation or participant records are required.

```bash
umask 077
uv run --no-project --python 3.12 --no-build --script research/replication/sites.py --download
python3 research/replication/forecast.py
python3 research/replication/grade.py --check
python3 research/replication/diagnose.py --check
```

[Conversion](sites.py) puts the three sets of observations under `.local/replication/`. [Selection](packets.py) uses only the pilot information. [Forecasting](forecast.py) then averages over the packet contents and saves private probabilities. [Scoring](grade.py) must reproduce those probabilities and match the published digest before it can read the evaluation partition.

To check the mathematics with invented data, run `uv run --locked python -m pytest -q research/replication`. The tests enumerate pilot subsets, ranking ties and packet draws for smaller budgets and compare with the exact calculation.
