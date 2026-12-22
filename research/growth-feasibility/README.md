# What can two noisy scans say about growth?

[Held-out aneurysm forecasts](aneurysm.md). Replay with the msm 1.9 archive.

Two sizes give one estimated rate. This synthetic example asks how far apart the scans must be, and what else is needed before that rate supports a statement about unusually fast growth.

Every population, unit and cutoff here is invented. Nothing is fitted to patient data. The results describe the model and must not be used to interpret a scan, assign a cause or choose care.

## Run it

From the repository root, with the [locked environment](../../pyproject.toml) active. No input files or network access are needed.

```bash
python -m pytest -q research/growth-feasibility
python research/growth-feasibility/two_scan.py
```

## The model

The rate is in doublings per arbitrary time unit. Growth is exponential between scans. Each log2 size has independent normal error with a known SD of 0.25. The estimated rate is the change in log2 size divided by the gap, with error SD `sqrt(2) × 0.25 / gap`.

Three populations have the same mean rate, 1. The wide and mixture populations also have the same variance, 0.40.

| Population | True rates | Share above 2 |
| --- | --- | ---: |
| Narrow | Normal, SD 0.20 | < 0.0001% |
| Wide | Normal, SD 0.63 | 5.7% |
| Mixture | 90% around 0.8 and 10% around 2.8, each SD 0.20 | 10.0% |

## Two scans can measure a rate without settling the tail

Suppose the estimated rate is exactly 2. The 95% interval below uses measurement error alone. The last three columns give the probability that the true rate exceeds 2 under each population.

| Gap | 95% interval | Narrow | Wide | Mixture |
| ---: | ---: | ---: | ---: | ---: |
| 0.5 | 0.61 to 3.39 | < 0.1% | 11.9% | 18.9% |
| 1 | 1.31 to 2.69 | < 0.1% | 22.0% | 55.6% |
| 2 | 1.65 to 2.35 | < 0.1% | 33.5% | 96.4% |

A gap of at least 1.39 brings the interval's half-width down to 0.5. Doubling the gap halves the error, if the rate stays constant. The error-only interval needs no population, but it gives no tail probability. The probability does, and here the choice of population matters more than the gap. An estimate far from the cutoff depends less on that choice.

Error also inflates the apparent tail. At a gap of 0.5, 8.7% of estimates from the narrow population exceed 2 although almost no true rates do.

## Why the mean cannot calibrate one patient's tail

1. **A mean does not fix a spread.** All three populations match it exactly, yet their true tails run from almost zero to 10%.
2. **Mean and variance do not fix a shape.** The wide and mixture populations match on both. Their tails still differ, and so do their answers for the same scans.
3. **A precise mean is still a mean.** More subjects shrink the uncertainty in the average. The differences between people remain.
4. **Averages do not transform.** The doubling time is the reciprocal of the rate. The reciprocal of the mean doubling time is generally not the mean rate, and doubling time breaks down as growth nears zero.
5. **Observed spread mixes two sources.** With one gap, larger measurement error and wider true variation can produce the same variance. Repeat scans with no growth, or several gaps, help separate them.

Calibration is a property of predictions over many comparable cases. In 20,000 simulated cases from the mixture at a gap of 0.5, 9.35% exceed the cutoff. The matching model predicts 9.70% on average and the narrow model less than 0.01%. This checks only the average prediction, not calibration at every probability. The simulated share at seed 0 is a low draw from an exact 10%. Twelve seeds averaged 9.95%.

Calibrating a tail would take individual rates from a comparable population, repeat-scan error, the selection rule and the follow-up times, then a test on held-out cases. Even then, the result is a frequency for similar cases, not a known probability unique to one person.

## The published example

A [2024 meta-analysis](https://pubmed.ncbi.nlm.nih.gov/39368222/) (PMID 39368222) pooled summary data from 33 studies and 3,959 patients with confirmed lung cancer. Its abstract reports pooled mean volume doubling times of 207 days for solid, 536 for part-solid and 669 for nonsolid cancers. It also reports that 34.9% of cancers were indolent, defined as a doubling time above 400 days or negative.

That percentage describes one slow-growth cutoff in a mixed group. The abstract does not give the shape of the fast tail, the scan error or the distribution within a subgroup. Its cases were also confirmed cancers, so they cannot stand in for unselected findings. None of its numbers set parameters here.

Only the abstract was read, from local PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6`, on 2026-12-22. The full text may report more of the distribution.

## Limits

- Real growth may slow, stop or change between scans. Two sizes cannot test that assumption.
- Error may depend on size, reader or scanner, and may be correlated or biased. Real scan times are often chosen because of earlier findings.
- The population parameters are treated as known. A real analysis must carry their uncertainty too, which widens the answer.
- The populations were chosen to show the problem. They are not estimates of how often it occurs.

**Next check:** use a public dataset with repeat scans at short and long gaps to estimate error and variation separately, then score tail predictions on held-out cases.
