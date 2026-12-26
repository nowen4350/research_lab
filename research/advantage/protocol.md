# Does faster permitting favor established installers?

## Test before scoring

This is a retrospective test of one mechanism in [the leverage question](../../frontier/questions.md#worlds-power). A common piece of software can reduce plan review time. Does more of the physical work subsequently go to installers with a large installed portfolio? Contractors may also take methods across markets. See [the DOE laboratory report](https://docs.nlr.gov/docs/fy22osti/81603.pdf#page=16), Tables 2 and 3. The software is SolarAPP+. This is an earlier form of automation. It gives no estimate of the effect of a general-purpose AI model.

**Already seen.** All three California pilots, their invited contractors, selected historical permit totals, pilot dates, inspection counts, some findings on duration and the deliberate invitation of high-volume firms. We read parts of the 2022 and 2023 reviews and California dashboard descriptions. We inspected the August 2020 [archive](https://www.californiadgstats.ca.gov/archives/interconnection_rule21_applications/), including fields, missingness, broad volumes through August, baseline activity and the matches below. Its footers say November 9, after the first pilot began. This is a measurement window, not a claim about what files were public at the time. No later application archive was opened or fetched before the lock.

**Budget.** Two utilities, one earlier file and one later file for the main comparison. One later revision check. No private business data. Target only published aggregates. Commit this plan, the [rule](pilot_screen.py) and the [portfolio digest](lock.json) before fetching the December 2022 application archive. Check revisions using December 2025. Keep the original verdict even if revisions disagree. If field spelling, encoding or date formats change, document the translation and preserve these definitions. A missing market in a required period leaves the affected decision unresolved. A test needs all three pilots.

## Population

Use PG&E and Southern California Edison, the two utilities serving the three pilot markets. [Application fields](https://www.californiadgstats.ca.gov/get_file/interconnected_applications_key/) give service city and county, not permitting authority. Identify each place by exact service city, county and utility after stripping whitespace and uppercasing. All three California pilots in Table 3 enter.

| Market | Launch | Peer service cities |
| --- | --- | --- |
| Pleasant Hill | 2020-11-03 | Lafayette, Byron |
| Menifee | 2021-05-04 | Temecula, Lake Elsinore |
| Stockton | 2021-07-01 | Manteca, Lathrop |

Each unit is a residential solar PV application approved for operation with positive reported DC size up to 10 kW. Count watts, rounding each application to the nearest watt with halves up. Count no solar-plus-storage, self-installs, applications with predecessor IDs, missing geographies, unknown self-installation, dates or unusable sizes. Include historically approved records that later became inactive. Do not erase initial approvals because of later changes. This selects small, apparently new systems. Eligibility for automated permitting, permit use, active fleet, realized electricity, profits and installer-owned plant are all unobserved.

Use each installer's California license number after removing a decimal suffix of zeros and leading zeros. Keep positive five to eight digit results. Assign other watts to a single unknown bucket in predictions and in all denominators. This cannot track corporate succession or common owners. Use neither customer information nor installer names for matching.

## Comparisons

Train on October 2017 through September 2018 by approval date. End before even the earliest pretrend window. Use the two places with the nearest training watts by multiplicative distance within utility and county. Require 40 training rows and five valid licenses. Exclude pilot cities and the other California places named in [the 2022 review, footnote 3](https://docs.nlr.gov/docs/fy23osti/85827.pdf#page=14). These are local comparisons. Other places may already have automated their own processes. The match is loose, particularly Lathrop. Use alphabetical place and lexical license ID order on exact ties.

Use twelve full months before launch and twelve full months after launch, dropping the launch month. Pilot invitations, shorter pilot windows, installations already in the pipeline and later changes can all affect those periods. Measure shifts in share of approved watts. For each pilot subtract the equal-weight mean change for its two peers, with each place's own leaders fixed from training. Compute these three decisions separately.

1. **L.** The five largest local licenses by training watts gain share relative to peers.
2. **X.** The ten largest licenses by training watts pooled outside the county across the two utilities gain share relative to peers.
3. **M.** Forecast every license's after-period share with its local training share. Mixing that share half and half with its training share outside the county improves total variation error by over one percentage point. Sum absolute share errors over the union, including unseen licenses at predicted zero and exits at realized zero, and divide by two. Use pilot markets only for this decision.

For each contrast require both the unweighted mean over pilots and at least two individual values strictly above the cutoff, zero for L and X and 0.01 for M. Ties fail. Use exact fractions. Cutoffs express research judgments. Leader groups can overlap. The three tests share observations. Their hit count has no sampling interpretation.

## Challenges

Compare the previous two twelve-month blocks before launch as a placebo. Show raw changes, each peer separately, changes corrected for the earlier gap, watts, application counts, overlaps between the two leader sets, unresolved license shares and each forecast error. Recalculate L and X with application weights of one and with a three-month lag after launch using the same before window. Treat these as sensitivity checks. Later additions are exploratory.

We have no matched identifier between the laboratory pilot and utility approvals. A favorable test supports a prediction about markets during a change. It cannot attribute the shift to that change. A causal claim would need an independent assignment, adoption, failed applications and matched installations. The separate [production question](../../frontier/questions.md#worlds-capital) also needs physical input, ownership and factory qualification data.
