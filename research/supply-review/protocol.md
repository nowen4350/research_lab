# Can a purchasing graph pick better cases to review?

**A retrospective test of single offers on later purchases.** A buyer has time to examine one in five eligible product–industry pairs. Does the graph improve that choice over counting recipients? Can national trade and historical material uses improve on procurement records? This test concerns reported offers. It cannot establish a production shortage or the effectiveness of an intervention.

## What we have seen

[Earlier work](../continuity/procurement.md) used October–March of FY2023–26 and found unstable one-offer differences and extensive [vehicle reuse](../continuity/vehicles.md). The new outcome window is April–September, using the December 2026 Defense archive series. The archive for FY2026 was located by a file header request. Its contents have not been used for this test at registration. Individual later stockpile orders, old studies, national trade and some example suppliers were already familiar. FY2024 and FY2025 counts, field support and some descriptions were inspected. This is neither a prospective forecast nor an independent sample of firms. Historical records in later downloads can reflect subsequent revisions.

## Population and comparison

Use the Defense awarding-agency files. A pair is a four-digit numeric product code and a six-digit manufacturing NAICS beginning 31–33. Count each distinct award key with a positive obligation once per pair per fiscal year. Require a single syntactically valid recipient UEI on the positive actions in that pair. Keep pairs with at least ten such keys. Use full FY2024 to describe procurement preceding the April–September 2025 training outcome, then full FY2025 for April–September 2026. No FY2026 actions enter the predictions.

A later purchase must be a positive base action (modification 0) on a purchase order or definitive contract (B or D), without a referenced parent. Require a usable office and solicitation identifier and a valid recipient. Collapse by office and solicitation across the year, before restricting to manufacturing. Remove identifiers or award keys seen in the prior fiscal year. Require one pair per solicitation and first qualifying date in the outcome window. Require a consistent positive integer offer count across all included rows. Compare only pairs with at least five such solicitations, each counted once. Report exclusions and repeat with missing counts set to one and to multiple, keeping the evaluation pairs fixed. Missing solicitation IDs are a separate coverage limit. These are recorded selections. Cancellations and unsuccessful requests are outside the files.

## Forecasts and action

Use the earlier transition to fit each fixed model below to the later one-offer fraction, weighting pairs equally. Use a ridge-penalized linear probability model, penalty 1 on each slope in the units below, unpenalized intercept, clamp outputs to [0,1]. The same transformation applies to training and test rows.

1. **Count** uses log(1 + awards), log(1 + recipients) and an indicator for at most three recipients.
2. **History** adds the prior one-offer fraction over the whole fiscal year on qualifying standalone selections, its presence and log(1 + known selections). Missing fractions enter as zero with the presence flag off. Use the same solicitation rules except no previous-year exclusion.
3. **Purchasing graph** adds log(1 + reported parent groups with recipient fallback), largest such group’s award fraction, share of award keys with a parent agreement, unique purchasing arrangements per award, share with a small-business code, and share with a missing or inconsistent parent UEI. Unknown vehicle identifiers leave the order separate. Grouping on reported parents tests a procurement field, not legal control.
4. **With materials** adds log(1 + distinct historically linked materials on reviewed customs lines), whether any is named in the pair's prior action text, and whether any linked material has a selected form with a majority origin by quantity. Use exact six-digit USGS 2010 industry links, separately reviewed unambiguous material sheets, and the [fixed form list](forms.json). Use the December cumulative Census file for the calendar year ending within the prior fiscal year, with labels and units matched to the 2024 edition. Never assign a national origin to a firm. No link can reflect missing coverage.

For each rule review the highest predicted fifth of **scorable** pairs rounded down, breaking ties by ascending product and industry. Compare mean actual one-offer fraction among those reviewed. This uses hindsight on which pairs have enough later purchases. Also freeze the list using only earlier eligibility, report attrition and bound yield if unobserved outcomes can be anywhere from 0 to 1. Report squared probability error for a random solicitation within a random scorable pair (Brier score). Report the number of distinct industries and leave-one-industry-out range of the yield difference. These are dependent observations.

Two separate predictions, fixed before scoring.

- Purchasing graph beats count by at least **five percentage points** in review yield and reduces Brier score.
- Adding the material variables improves yield over the purchasing graph by at least **one percentage point** and reduces Brier score.

Require at least 100 scorable pairs and 20 industries overall. Otherwise both remain open. Thresholds, sample rules and equal review costs are study choices. Success means a useful lead on this proxy within this comparison. Retain simpler alternatives, including history alone, and publish failures. Any follow-up after scoring is exploratory. Commit an ordered prediction digest before opening the FY2026 archive.

Before scoring, a synthetic check with two different recipient IDs on one award exposed an ambiguity in the solicitation filter. Exclude a request if any of its base award keys names multiple recipients or appears under multiple office–solicitation pairs in that year. Multiple different award keys on one solicitation remain allowed. No FY2026 outcomes were opened.
