# What if the exports need to last?

[Population check](populations.md) breaks this result down by exporter size and Atlas ranking membership.

**Requiring three consecutive years reverses the observed ranking.** Selecting products closest to the specialization threshold yielded 11.20 confirmed sustained successes per 100 research slots. The trained industry model yielded 10.48. The direct sort lost in one cohort and missing records could reverse the pooled result, so neither cleared the decision rule.

[Protocol](persistence-protocol.md) · [Previously frozen lists](threshold-lock.json) · [Outcomes](persistence.json) · [Gap audit](gaps.json)

### Same budget, different endpoint

Keep the [same 9,100 slots](threshold.md). A sustained success requires both a revealed comparative advantage of at least one and at least $1 million in annual exports in **each** of years three, four and five. One observed failure settles a negative. Otherwise incomplete records remain unknown. Prices are nominal. The original 2004, 2009, 2014 and 2019 lists predate this change of endpoint in the analysis, which is exploratory.

| Selection rule | Year five only, $1M | Three years, $1M | Three years, $10M |
|---|---:|---:|---:|
| Uniform | 2.55 | 1.03 | 0.59 |
| Industry | 18.21 | 10.48 | 6.13 |
| RCA bands | 17.39 | 10.36 | 6.31 |
| Exact RCA sort | 18.27 | 11.20 | 6.93 |

The reversal is relative to the original [single crossing with no dollar floor](threshold.md). With a year-five dollar floor alone the two rules are close. All year-five $1M values reproduced the earlier counts in every cohort. These measures describe sustained trade and do not identify the producer or buyer.

The direct sort gained +0.91, −0.29, +0.74 and +1.49 per 100 by cohort on the primary sustained outcome. Keeping all selections fixed, 5,000 paired country resamples gave a central 95% range of +0.10 to +1.34. Completing the unknown labels gave bounds of −0.34 to +2.52. At $10M the corresponding ranges were +0.29 to +1.34 and −0.25 to +2.60. Resampling observed countries does not resolve missing values.

### Which missing records matter?

After scoring, we audited every unresolved product selected with positive probability by either the exact sort or industry. With ties, 610 unresolved country-product-cohort rows represent 239.90 industry slots and 307.73 direct-sort slots. Of those rows, 14 lacked an entire country-year and 596 lacked a product observation in a reported country-year.

**Only 120 of those 610 could move the result toward industry.** The model must recover more than about 67.8% of the available selection-weight difference on these rows to overturn the lead, even if no additional positives favor the sort. At least 66 rows would need positive labels under the most favorable ordering. This is a sensitivity calculation with no assumption on the likelihood of those labels.

A [separate aggregation](check_detail.sql) checked all 42,618 follow-up years for products on either list, including already settled outcomes. All 39,109 reported headings matched summed six-digit export values to the dollar. None of the 3,509 missing headings had a six-digit value to recover. Agreement between two views from the same provider cannot establish that absent records mean zero. A different reporting source would be more useful than a more detailed cut of this release.

## Replay

Use the cached [Atlas core](../../data/collections/atlas-v1.json) from the repository root. The first command verifies the ranking and year-five counts. The second reproduces the subsequent gap audit.

```sh
python research/export-entry/persistence.py | diff - research/export-entry/persistence.json
python research/export-entry/followup_gaps.py | diff - research/export-entry/gaps.json
python -m pytest -q research/export-entry
```

The [shortlist vector conventions](leads.md#replay) apply, with sustained and year-five hits as first and second outcomes at each floor. Gap vectors contain rows, industry slots, direct slots, excess industry weight and excess direct weight. Detail counts follow the SQL column order.
