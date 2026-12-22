# The population changes the answer

**For country-years already exporting at least $10 billion, the simple sort found more sustained export leads in every cohort.** It led by 2.39 per 100 slots and still led when all unresolved cases were completed against it. The population changes were prompted by inspecting the missing cases. This is a post hoc finding for replication.

[Protocol](population-protocol.md) · [Code](exporter_groups.py) · [Results](populations.json) · [Earlier gap audit](persistence.md)

## What prompted the check

Of 120 unresolved cases with higher selection probability under the industry model, 112 were outside the Atlas ranking set. Four areas accounted for 63 of them. The release lists Heard Island and McDonald Islands (23), Bouvet Island (19), South Georgia and the South Sandwich Islands (11) and Antarctica (10). The original experiment gave each area the same ten places as any large exporter. The flag describes membership in the release's ranking and may reflect later information.

We kept all original lists and fits. Subsets include entire lists with the flag or with recorded baseline exports above a specified floor, including equality. The two dollar cutoffs were existing bins of the industry model. The sets overlap. The baseline floors allow entry and exit over time.

## Sustained specialization at $1 million or more

| Population | Lists | Industry per 100 | Direct sort per 100 | Sort gain under all completions | 95% resampling range |
|---|---:|---:|---:|---:|---:|
| All | 910 | 10.48 | 11.20 | −0.34 to +2.52 | +0.10 to +1.34 |
| Ranked | 583 | 15.17 | 16.50 | +1.19 to +1.95 | +0.36 to +2.29 |
| ≥$10B at baseline | 319 | 19.28 | 21.66 | +2.39 to +2.48 | +0.99 to +3.81 |
| ≥$100B at baseline | 123 | 22.13 | 26.42 | +4.29 to +4.29 | +1.78 to +6.84 |

The outcome requires specialization and at least $1 million in exports in years three, four and five. The intervals resample countries 5,000 times with queues fixed. There were 93 countries in the $10B set and 37 in the $100B set. The ranked set still favored industry in 2009. The two dollar-defined subsets favored the direct sort in all four periods.

For the original one-year crossing without the dollar floor, the sort's gains per 100 were −0.90 overall, +0.02 among ranked economies, +2.48 for $10B and +4.92 for $100B. Only the last two had consistent signs in every period with both ranges above zero. Neither rule had missing outcomes on its selected $100B lists.

These results compare existing forecasts on different populations. They cannot tell us whether training exclusively on larger exporters would improve the model. Our [tie-break comparison](precision.md) examines whether a direct sort has a built-in advantage in precision because the model rounds starting positions into bands.

## Replay

With [Atlas core](../../data/collections/atlas-v1.json) cached, the command checks both all-population controls before comparing subsets. Differences report the estimate followed by the two missing-label endpoints.

```sh
python research/export-entry/exporter_groups.py | diff - research/export-entry/populations.json
```
