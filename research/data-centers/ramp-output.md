# How quickly do new gas plants reach normal output?

**New combined-cycle plants ran near their later level almost immediately after the reported commercial month.** At 23 US sites, months 1–3 averaged 65% of summer capability, or 92% of output in the same calendar months a year later. Simple-cycle turbines also ran early, but at only 16%, because of how they are used.

These are observed loadings. They reflect demand, prices, outages and weather as well as readiness, so they do not show how fast a turbine can physically ramp. This is an exploratory measurement made after the outcomes were known.

## Results

Loading is net gas generation divided by summer capability × hours. Month 1 is the first full month after the first unit's reported commercial month. Every site below reports all 24 months.

| Months after commercial month | Combined cycle, 23 sites, 20.6 GW | Same months, year two | Ratio | Simple cycle, 9 sites, 2.6 GW | Same months, year two | Ratio |
|---|---:|---:|---:|---:|---:|---:|
| 1–3 | 64.6% | 69.9% | 92% | 15.9% | 17.2% | 92% |
| 4–6 | 60.1% | 73.4% | 82% | 11.7% | 18.9% | 62% |
| 7–12 | 60.9% | 65.3% | 93% | 9.9% | 11.4% | 87% |
| **1–12** | **61.6%** | **68.5%** | **90%** | **11.7%** | **14.8%** | **80%** |

- **Combined cycle does not follow a long, steady ramp.** Loading was 60%, 68% and 66% in months 1, 2 and 3. The weakest quarter relative to year two was months 4–6. Of 23 sites, 13 had a month at 80% of their own year-two average by month 1, and 20 by month 3.
- **The first year was still lower.** It fell short at 18 of 23 combined-cycle sites. Dropping any one site leaves the 12-month ratio between 89% and 91%.
- **The simple-cycle ratio is fragile.** Dropping one site moves the 12-month ratio between 72% and 88%. The loading level says more about these plants than the ratio does.
- **Larger 12-month panels agree.** Months 1–12 averaged 62.6% at 25 combined-cycle sites (22.7 GW) and 11.2% at 10 simple-cycle sites (2.9 GW).
- **Staggered units do not drive the combined-cycle result.** The 20 sites whose units all entered in one month have a 12-month ratio of 90%. For the six such simple-cycle sites it is 67%.

## Using this in a ramp

For 1 GW of summer capability over the 12 full months after the commercial month, at 8,760 hours:

| | Year one | Year two | Shortfall |
|---|---:|---:|---:|
| Combined cycle | 5.4 TWh | 6.0 TWh | 0.6 TWh |
| Simple cycle | 1.0 TWh | 1.3 TWh | 0.3 TWh |

A straight-line ramp from zero over `R` months, with `R` at most 12, loses `R/24` of the first year. The combined-cycle shortfall equals `R` = 2.4 months. That converts the energy lost over a year. The monthly figures do not follow such a line. For a schedule, starting at about 60–65% loading in the first full month fits these sites better than a slow climb from zero.

Do not use the simple-cycle shortfall as a ramp. These turbines are often run for peaks and reserves.

## The commercial month and test power

- **Commercial month:** combined-cycle output was 71% of capability across 22 reporting sites if units are counted for half the month. That is about 36% of a full month. The files give no start day, and this month can include test power.
- **Before it:** only 2 of 26 combined-cycle sites that report monthly show positive earlier output in the opening year, totaling 477 GWh. One of 12 simple-cycle sites does, at 7 GWh. This cannot measure how long commissioning takes. The site rules drop any plant with gas records in the previous year, and earlier test output may go unreported.
- **Construction and delivery:** time from turbine delivery to the commercial month is outside this measurement.

## Sites and exclusions

Start from the 54 sites in the [annual opening study](output.md), with starts in 2019–25, a new gas turbine and no earlier gas records. The code reproduces that study's plants, units, nameplate and annual net generation exactly for each year. Any site with a CT, CS or CA unit counts as combined cycle, including one that also has a simple turbine.

| Sites | Combined cycle | Simple cycle |
|---|---:|---:|
| New sites | 27 (23.4 GW) | 27 (4.1 GW) |
| Not a monthly reporter | −1 | −15 |
| Fewer than 24 later months by October 2026 | −2 | 0 |
| Another gas unit in or near the window | 0 | −1 |
| A blank month | −1 | −2 |
| **24-month panel** | **23** | **9** |
| Site size in the panel, MW: smallest, median, largest | 224, 1,000, 1,782 | 131, 314, 445 |

**Annual reporters have to be excluded.** EIA estimates their monthly values from a yearly total, so those months cannot show a ramp. This removes most small simple-cycle sites, and the result says little about plants under 130 MW.

## Method and limitations

- Use EIA-923 page 1 net generation for reported fuel `NG`, by plant and month. Require frequency `M` in every annual file the window touches. The 2026 file is preliminary, runs through October and has no frequency field. A blank month is missing. A reported zero counts as zero.
- Commercial dates and summer ratings come from the first November generator list after the opening year. Later units in the opening year join the denominator at their own start month, at half weight in that month. Their test power cannot be separated from the output of units already running.
- Exclude a site if a gas unit from a later year starts within the window or the next six months.
- Year two is a comparison period, not proof of mature output. It removes the average seasonal pattern but not year-to-year changes in gas prices, weather or major outages.
- Output from oil or other fuels is left out. Loading can exceed 100% of a summer rating in cooler months.
- Sites that added turbines beside older gas units are excluded, as are plants with gas records in the year before they opened. The sample may differ from the plants due in [2027](turbines.md). It covers plants that entered service, so it says nothing about delays or cancellations.

## Replay

Recompute the pooled ratios from the saved monthly totals, then run the tests:

```sh
uv run --locked --offline python research/data-centers/ramp_output.py
UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_ramp_output.py
```

Rebuild everything, including site medians and the drop-one-site checks, from nine EIA-923 archives and nine November lists. This takes about 40 seconds with six processes:

```sh
uv run --locked --offline python research/data-centers/ramp_output.py .local
```

Source hashes are in the [output](output-files.json), [past](past-files.json), [schedule](grid-files.json) and [calendar](calendar-files.json) manifests. [Full results](ramp-output.json)
