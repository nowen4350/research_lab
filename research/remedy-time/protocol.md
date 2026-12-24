# Does an over-the-air recall reach vehicles sooner?

Protocol 1, December 24, 2026. Internal historical test. We selected the frame, read remedy descriptions and saw filing and owner dates before making predictions. We have seen completion data on six [different pump campaigns](../constraint-tests/pumps.md). The selected campaigns' quarterly outcomes were not consulted in designing the test. The frame can reflect changes made after the endpoints. This is a test with hidden outcomes, not a prospective forecast.

## Prediction and decision

In **all six primary pairs**, predict that by 180 calendar days after receipt of the defect or noncompliance report, the fraction reported remedied for the campaign listing only an over-the-air software update exceeds that for its physical counterpart by **more than 10 percentage points**. A ten-point gap would be material at a scale of thousands of entries. It is a chosen hurdle, not an estimate from the literature. Use a strict test with fractions before rounding. For each pair classify as follows.

- **Clears** if even the smallest lead consistent with the observations exceeds 0.10.
- **Fails** if even the largest possible lead is at most 0.10.
- **Open** otherwise. A missing series contributes [0,1]. Keep the pair.

The conjunction fails on any failure, clears only with six clearances and is open otherwise. Report the number of clearances, failures and unresolved pairs, the manufacturer breakdown and every interval. Share the same input whenever a campaign recurs. Four remote campaigns, six physical campaigns and three manufacturers enter. Equal weighting of six comparisons is descriptive. Do not treat them as independent trials or add vehicle populations across campaigns. This is a deliberately strong prediction. A failure is evidence against universal reach at this threshold within these matches. It cannot identify a causal effect.

## Frozen comparison set

Use the December 24 [NHTSA flat file and field definitions](frame-files.json). [Selection code](frame.py) reads 250,320 rows, groups vehicle filings dated 2020–25 by complete campaign number and checks constant filing fields within each group. This leaves 5,438 campaigns. Use each potential population once. Search the corrective summary for “over the air” with spaces or hyphens, or the word OTA, case insensitive. There were 124 mentions. The technique may miss other descriptions.

Pair a mention with a nonmention when the filing manufacturer and **set of make, model and model year triples** match as printed, the two report receipt dates are at most 182 days apart, both populations reach 1,000, and the larger is at most four times the smaller. Preserve text anomalies. No sequential matching, optimal pairing or automatic correction of labels. These criteria were chosen after examining candidate counts, before retrieving outcomes. The [24-campaign frame](frame.json) carries a digest of each source summary. The [pair lock](pairs-lock.json) includes the prediction digest for all 15 pairs. Its manually reviewed groups are as follows.

- Six **primary** comparisons. The summary lists an over-the-air update without a dealer alternative against a physical service, repair or inspection. The software campaign's notice field cannot precede receipt. The listed route need not be the actual installation method.
- Four **choice** comparisons allow a dealer alternative to remote updates. Two **before** comparisons have an owner date before the filing. Score both groups separately as secondary observations.
- Three **ineligible** comparisons involve either a software and hardware combination or a superseded dealer update requiring further work. Keep them visible without scoring.

The matching leaves size, affected builds, connectivity, defect type, urgency, prior work, timeliness of notice, corporate condition and willingness to respond unequal. No observation identifies engineering cost, AI use, the time of writing a patch, an individual vehicle's completion or the labor avoided.

## Observing a deadline between reports

Seek manufacturer quarterly and annual tables published by NHTSA for all scored campaigns. Take the most recent accessible cumulative table with quarter rows by its printed update or submission date. If multiple versions are available, keep them and note conflicting observations. Use the latest filing for ties in update date, then the most quarter rows and finally the URL in lexical order. Annual totals never fill a missing quarter. Record retrieval gaps. A report may have been revised or filed after the target date. The test concerns the trajectory described by the retrieved records, not how much was publicly known on a given day.

Use the **Total Remedied** count, including inspections not requiring a fix and returns to inventory when so defined. Keep removed and unreachable items in the denominator. Do not add them to completions or subtract them from the total. [49 CFR §573.7](https://www.law.cornell.edu/cfr/text/49/573.7) explains the reporting clock. Calendar quarters can start at different ages of a campaign. Report number one is not a common service duration.

Set day zero to RCDATE, the date the agency received the report, and add elapsed days. Assume the count refers to calendar quarter end. If the filing predates that end, let its actual date range from filing through the end. Assume a common population in the interval spanning the frame and all printed quarterly populations, at least the largest completion count. This treats population changes as measurement error. It fails for a genuinely changing group.

Use all observed rows of the selected table. Take the largest cumulative count definitely dated on or before the deadline, divided by the largest population, as the lower bound. Take the smallest count definitely on or after, divided by the smallest feasible population, capped at one, as the upper bound. Missing sides give zero and one respectively. If successive counts decrease, multiple rows claim the same quarter, counts exceed their populations or the data are inconsistent, keep the series uninformative for this test. No interpolation. Bounds assume the number completed on a fixed cohort never decreases. For a difference subtract the opposite endpoints. [Implementation](bounds.py) and [tests](test_bounds.py) define the exact logic.

## Stress tests

- Repeat at 90 and 365 days. At 180 days separately start from the flat file's ODATE, allow each count to fall anywhere between quarter end and filing, and hold the denominator fixed to the flat file. Retain uninformative intervals. Note disagreements between the notice date fields in different sources.
- With fixed denominators, report the smallest whole count allowance in **each** campaign that can erase a strict primary lead over the chosen hurdle. Allow overstatement on the software side and understatement on the physical side. This is a sensitivity measure. The true error rate is unknown.
- Compare two physical campaigns, 24V456 minus 24V457, for the same vehicle and filing date. Flag a gap definitely above ten points in either direction by day 180. A large gap would demonstrate a nonsoftware source of separation. An unresolved gap is not evidence for equivalence.
- Keep the main test unchanged if retrieval is poor. Do not replace missing campaigns with better documented ones. Flag every extra analysis as exploratory.
