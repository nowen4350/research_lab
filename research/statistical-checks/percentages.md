# When does a fraction disagree with the percentage?

**One table can change which number we trust.** A [pathology abstract](https://pubmed.ncbi.nlm.nih.gov/31446465/) pairs 30/146 with 34% for missing information on vasoinvasive growth. The fraction gives 20.55%. At a denominator of 146, either 49 or 50 would round to 34%. Two calculations in the paper favor 50.

- [Table 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC6828829/#Tab3) reports the field present in 96 of 146 reports. Subtraction leaves 50.
- [Table 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC6828829/#Tab4) splits the missing counts into 23/41 and 27/105. Adding gives 50/146, or 34.25%.

These calculations use the same reports. They check consistency within the article. They do not establish what the authors intended or independently validate the underlying observations.

## How much did the screen find?

The [local topic database](../cholangiocarcinoma/) includes direct and broader biliary terms. An exploratory [query](../cholangiocarcinoma/reported_percentages.sql) looks for `n/N (p%)` in abstracts, allowing certain intervening nouns such as *patients* or *assessments*. We chose the pattern after seeing [this 2026 report](https://pubmed.ncbi.nlm.nih.gov/41955548/). We separated the snapshot's 2026 records to show how much the example contributes. Neither period is a blinded test.

| Year | Abstracts | With a match | Expressions | Outside rounding | Papers with a gap | Gaps ≥ 5 points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1990–2025 | 25,945 | 215 | 581 | 52 | 38 | 7 |
| 2026 | 2,336 | 22 | 47 | 5 | 4 | 2 |
| Total | 28,281 | 237 | 628 | 57 | 42 | 9 |

[Counts by scope](../cholangiocarcinoma/results.json) use PubMed `full-pubmed26n1767-e21942ab6af869c6`. The search accepts 1–7 digits in each count, a positive denominator, `0 ≤ n ≤ N` and percentages from zero to 100 with up to three decimal places. If `s` is ten raised to the number of decimal places and `u = p × s`, flag `2 × |100 × n × s − N × u| > N`. A tie counts as compatible. This treats the percentage as an unweighted fraction rounded to the printed precision. Truncation, weighting and differing populations can defeat that assumption.

## What happened in the nine largest gaps?

A first pass checked all nine expressions at least five percentage points apart in seven abstracts. The threshold limits the reading budget. We have no error rate for the collection or estimate of how often the parser misses problems.

| Source and count | Printed | From the fraction | What the surrounding text adds |
| --- | ---: | ---: | --- |
| [31446465](https://pubmed.ncbi.nlm.nih.gov/31446465/) · 30/146 | 34% | 20.55% | See the two table rows above. |
| [29247982](https://pubmed.ncbi.nlm.nih.gov/29247982/) · 36/48 and 14/192 | 97.3%, 63.6% | 75%, 7.29% | The preceding clause gives operable groups of 37 and 22. Both percentages work for those subgroups. |
| [34102690](https://pubmed.ncbi.nlm.nih.gov/34102690/) · 2/4 | 11.1% | 50% | The surrounding comparison uses 18. Two of 18 gives 11.1%. The choice changes the question. |
| [18338129](https://pubmed.ncbi.nlm.nih.gov/18338129/) · 1/23 | 43% | 4.35% | The three reported counts add to 23. The intended percentage remains uncertain. |
| [31231470](https://pubmed.ncbi.nlm.nih.gov/31231470/) · 5/17 | 34.5% | 29.41% | The [full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6570464/) repeats the pairing. Repetition leaves it unresolved. |
| [41955548](https://pubmed.ncbi.nlm.nih.gov/41955548/) · 37/54 people | 84.6% | 68.52% | The three group counts add to 37 of 54. Changing either count alone cannot give 84.6% at this precision. |
| [41955548](https://ascopubs.org/doi/10.1200/PO-25-00621) · 69/85 assessments | 72.6% | 81.18% | With 69 fixed, only 95 fits. An adjacent comparison uses 95 for another marker. Borrowing its denominator would require source confirmation. |
| [35242226](https://pmc.ncbi.nlm.nih.gov/articles/PMC8831103/#table1) · ECOG 0/1 | 63.4% | Inapplicable | False alarm. These are performance categories. The [narrower query](../cholangiocarcinoma/cca_fractions.sql) already drops denominators of one but also misses counts followed by nouns. |

Keep the printed values and the candidate interpretations separate. Before using a disputed value, check the population, unit, full text, supplements and any corrections. In particular, repeated assessments need a different denominator from people. A sensible next check is a second, independent reading of a sample that includes smaller gaps, compatible expressions and abstracts with no extracted counts.

## Replay

With Git alone, run `just verify-numbers`. For an individual claim, run the first command below and keep any printed trailing zeroes. An empty range means no compatible whole number. A null upper bound means there is no finite maximum.

```bash
python3 research/statistical-checks/ratios.py 69 85 72.6
data/pubmed/sql --cca < research/cholangiocarcinoma/reported_percentages.sql
python3 research/statistical-checks/ratios.py --review-sql | data/pubmed/sql --cca
```

The last two commands use the installed [topic database](../../data/pubmed/). To verify the seven abstracts and the two table rows offline, save the [local paper](../../papers/) output of `python3 -m papers --json show pmid:NUMBER` as `NUMBER.json` per paper and the [version 1 XML](https://pmc-oa-opendata.s3.amazonaws.com/PMC6828829.1/PMC6828829.1.xml) as `PMC6828829.xml` in a private directory. Pass it to `python3 research/statistical-checks/ratios.py --records .local/statistical-checks`. The script verifies the transcriptions and table arithmetic. Interpretation remains a reading task.
