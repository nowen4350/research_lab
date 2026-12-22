# Can this study distinguish an early warning from a twenty-year effect?

**It cannot isolate year 20.** In a Swedish registry study the final interval pools all follow-up from year ten onward. We can test whether earlier associations persist into that interval. A relationship at a particular later year is unidentified.

The local lookup was `python -m papers show pmid:22240785` in PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6`. We checked the [published methods and tables 1 and 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC3305961/). This is an exploratory calculation on one published cohort. It addresses incidence of a first primary cancer. It says nothing about prognosis after diagnosis.

## Who enters and leaves?

Between 1965 and 2008 Swedish inpatient records identified people with gallstones. The operation group had a cholecystectomy code and gallstone diagnosis. Membership in the other group required no recorded operation during the study. The index date was discharge from the first qualifying hospitalization. The biological onset of stones is unknown. The analysis removed the first year's events and person-time.

| Study group | People | Median follow-up | Person-years |
| --- | ---: | ---: | ---: |
| No recorded operation | 192,960 | 6.4 years | 1,440,848 |
| Operation | 345,251 | 11.9 years | 4,854,969 |

The published reference incidence comes from national age, sex and calendar strata. Neither group is a randomized comparison for the other. The operation definition uses information across follow-up. Hospitalization favors more severe disease, and selection for surgery can depend on factors that also influence subsequent outcomes.

A possible stock-and-flow representation tracks people in observed follow-up. Latent states are hypothetical. Emigration and administrative end stop observation. Death and another first cancer compete with the endpoint. Non-melanoma skin cancers did not end follow-up.

```text
eligible after first year → no detected cancer → occult disease → detected cancer of interest
                              ↓                     ↓
                           death or other first primary cancer
```

A causal sketch distinguishes illness from its detection. Arrows describe proposed paths, without estimating their strength.

```text
age and comorbidity → surgical eligibility → operation
age and comorbidity → survival to later follow-up
severity → hospitalization → diagnostic attention → recorded diagnosis
occult cancer → hospitalization
occult cancer → recorded diagnosis
gallstone history → possible long-term disease pathway → occult cancer
```

Severity can also affect the decision to operate. Undiagnosed cancer could prompt the admission itself. Extra attention can advance the diagnosis date. Later intervals include only those still observed and at risk. A falling standardized ratio alone cannot distinguish those explanations from a change in underlying incidence.

## Projecting the last published interval

In each site and group separately, reconstruct expected cases E as observed cases divided by the published standardized incidence ratio (SIR). Treat counts as Poisson with mean E times a constant rate ratio. Start with a Gamma prior with shape and rate 0.5. For a set of earlier intervals, the posterior mean ratio is (0.5 + sum of observed counts) / (0.5 + sum of expected counts). Multiply by the reconstructed late E. The ranges integrate over the fitted rate using a Gamma-Poisson predictive distribution.

| Group and site | Observed from year ten | Using years 1–9, mean [95% range] | Using only years 5–9 |
| --- | ---: | ---: | ---: |
| No operation, intrahepatic | 19 | 23.1 [13,35] | 16.2 [7,29] |
| No operation, extrahepatic | 43 | 56.1 [39,75] | 31.2 [17,48] |
| Operation, intrahepatic | 43 | 67.4 [45,93] | 64.9 [39,96] |
| Operation, extrahepatic | 89 | 175.6 [138,216] | 124.5 [87,167] |

Excluding years 1–4 lowered the absolute discrepancy in each row. The sum fell from 128.3 to 72.1 cases, mostly from the last row. Fewer training events also widen some intervals. This uses the late count itself to reconstruct the late reference exposure. It is a retrospective check conditional on that exposure, with no independent forecast validation. The ranges ignore uncertainty in reference rates, dependence and changes in observation. The [calculation](lag.py) checks sensitivity to rounding each SIR by ±0.005 and varying the prior toward either zero or two pseudo-events.

## Why twenty years remains open

For extrahepatic disease after surgery the published late ratio was 0.87. Suppose, purely for illustration, that a quarter of the expected late cases came from year 20 onward. A ratio of 0.50 there and 0.9933 in years 10–19 would fit. So would 2.00 there and 0.4933 in years 10–19. Both weighted averages equal 0.87 up to rounding. The paper does not supply that quarter share. Even knowing the share would leave two rates to estimate from one total.

The next useful observation is a split of both observed and expected counts at 20 years, with numbers at risk and competing events. For causal interpretation also obtain actual operation times, eligibility, prior symptoms and diagnostic testing. A longer maximum follow-up alone cannot recover those data.

## Replay

```sh
python research/cholangiocarcinoma/lag.py | diff - research/cholangiocarcinoma/lag.json
python -m pytest -q research/cholangiocarcinoma/test_lag.py
```

[Output](lag.json) records the conditional means, count ranges, rounding ranges and prior sensitivity. The checks reproduce the four published event totals and verify the two alternative late histories.
