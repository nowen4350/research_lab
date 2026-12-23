# What does an electricity request tell us?

**A request is a poor estimate of immediate demand.** For data centers with 2022–24 in-service dates, the Texas grid operator ERCOT found that peak consumption per site averaged **49.8% of the requested MW**. It used this evidence in its [2025 forecast, p. 9](https://www.ercot.com/files/docs/2025/04/08/ERCOT-2025-Long-Term-Load-Forecast-Report.pdf#page=9) to adjust additions for non-crypto data centers. The study does not establish what mature facilities eventually used. Reserved growth space, phased installation, scheduling and unused equipment can all lower peak draw.

## Four distinct populations

| Source | Population | Observation |
|---|---|---|
| [2025 load forecast, p. 9](https://www.ercot.com/files/docs/2025/04/08/ERCOT-2025-Long-Term-Load-Forecast-Report.pdf#page=9) | Recent data center sites, 2022–24 in-service dates | 49.8% per-site peak against requested MW. No installation count. |
| [Revised operations update, p. 16](https://www.ercot.com/files/docs/2026/02/04/9.3-System-Operations-Update-REVISED.pdf#page=16) | About 400 cloud, storage, colocation and AI sites of at least 1 MW, excluding mining | Actual MW rose 15.5% from January 2025 to January 2026. |
| [November 2026 operating report, p. 9](https://www.ercot.com/files/docs/2026/12/17/ERCOT-Monthly-Operational-Overview-November-2026.pdf#page=9) | Loads approved to energize, a broader category than data centers | 9,456 MW approved. Individual monthly maxima summed to 4,833 MW, or 51.11% of approval. |
| [December 2026 survey, pp. 4, 16, 35](https://www.ercot.com/files/docs/2026/12/10/ERCOT-Data-Center-State-and-Community-Impact-Report-2026-.pdf#page=4) | Proposed facilities of at least 25 MW, including crypto, still seeking connection | 429 of 433 responses analyzed, from 465 solicited. Developers requested 177.4 GW and projected about 1,100 TWh of grid consumption in 2032. |

Do not average these percentages or treat any as a share of GPUs installed. The first is a site comparison. The third divides two totals. The fourth is a statement of intent. The 1,100 TWh figure, capped by ERCOT at each facility's request running all year, would average about 125 GW over the 8,784 hours of 2032. The [US reference scenario](energy.md) has a different geography, year and scope. The Texas proposals alone exceed that entire 2030 national scenario in energy. This illustrates the risk of using application totals as a forecast.

## How much can the sites supply themselves?

ERCOT's [power chapter, pp. 35–41](https://www.ercot.com/files/docs/2026/12/10/ERCOT-Data-Center-State-and-Community-Impact-Report-2026-.pdf#page=35) distinguishes standby equipment, resources intended to supply normal operations and resources that can deliver when needed. Of about 185 GW in on-site plans including storage, 93 GW were for backup and about 60 GW for normal supply. These categories leave other roles. About 86% of the 185 GW was still at the planning stage.

| Developer statements among 429 proposed facilities | Facilities |
|---|---:|
| Building or planning any on-site generation or storage | 332 |
| Planning to run on-site primary generation in normal operations | 76 |
| Primary nameplate capacity at least as high as their 2032 gross peak | 51 |
| Of those 51, plans include some firm generation | 27 |
| Of those 51, expecting zero net grid draw in 2032 | 14 |

The last two counts are both subsets of 51. ERCOT explains on [pages 5–6](https://www.ercot.com/files/docs/2026/12/10/ERCOT-Data-Center-State-and-Community-Impact-Report-2026-.pdf#page=5) that even those 14 facilities could still rely on the grid for stability or when their generators go offline. A site with some firm supply can still need the grid at its peak. [Hourly examples](hourly.md) show why the timing matters.

There is also a trade between water and power. [Pages 7–8 and 55](https://www.ercot.com/files/docs/2026/12/10/ERCOT-Data-Center-State-and-Community-Impact-Report-2026-.pdf#page=7) describe less evaporative cooling but potentially more electrical load on hot days. Of 429 sites, 325 reported water plans. Their projected withdrawals total roughly 4.4 billion gallons a year, and nine sites account for about two thirds. Another 104 had yet to report. The [measured operator data](materials.md) cover other portfolios.

## What the measured peaks bound

At any common hour, each site's demand is bounded by its individual maximum for the month. Adding those bounds gives a common-hour ceiling. The peaks may occur at different times. For example, two sites each peaking at 2 MW could coincide at 4 MW or take turns at 2 MW. Neither peak alone recovers actual energy.

Take the reported sum as exact and assume the individual maxima bound every site's hourly means. Then 4,833 MW is a ceiling on simultaneous hourly demand from that group. For a local Texas November with [one extra hour on November 1](https://www.ercot.com/services/comm/mkt_notices/M-B103026-01), the corresponding energy ceiling is 4,833 MW × 721 hours = 3,484,593 MWh. Use 720 hours if the underlying period instead spans a fixed 30 days. These are conditional bounds subject to rounding and reporting coverage.

[Lean application](../../proofs/Studies/DataCenters.lean) `Studies.DataCenters.november_peak_bound` proves both inequalities for any hour count using `Finset.sum_le_sum`. [Tests](test_buildout.py) enumerate 729 pairs of short load histories. The [extractor](operators.py) checks the reported peaks, definitions and survey counts against the four [archived documents](operator-files.json). See [aggregates](operator-results.json) and [replay](README.md#replay).

Run `just verify-operators .local` to check the full operator table against its nine archived sources. Only the November operating report supplies the sum of peaks. Then run `just verify-proofs`. The [numerical check](../../proofs/CheckPeak.lean) reads the three published quantities and asks Lean to derive the stated ceiling. The [dependency record](../../frontier/lineage/peaks.json) separates a correction to the sum of peaks from a change to the hour convention. The second would affect the energy calculation alone. Neither check establishes that all loads were measured over the same period.

The next check needs comparable groups at fixed time since energization. Follow the same sites at three, twelve and twenty-four months, comparing original requests, monthly peaks and energy with their planned ramp. Retain projects that never energize separately. That would distinguish delayed construction from routinely ordering headroom.
