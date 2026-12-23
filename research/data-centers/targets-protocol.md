# Two forecasts to check after 2027

Recorded December 22, 2026. No 2027 outcomes are available. The [lock](targets-lock.json) records inputs, code, comparisons and predictions. Historical comparisons, site reviews and choices of tests are exploratory. These future observations will test two individual forecasts, with no claim of independent replication across years.

## US gas projects scheduled to start in 2027

Take the November 2026 [EIA-860M](https://www.eia.gov/electricity/data/eia860m/) Planned sheet, excluding the separate territory tabs. Use [cohort](calendar_fleet.py) for 2027 and `NG` as the energy source, covering 158 generators with 12,487,500 kW of planned nameplate. Retain every announced stage. Neither the December site audit nor later plant notices change the forecast.

Use the archived **November 2028** inventory as the final observation, matching the revision lag used in training. Freeze its source URL and byte digest before processing. Match unique plant and generator identifiers with the same fuel, no conflicting planned entry and operating status `OP`. Count starts dated January–December 2027 only. Sum **original** nameplate kW over matches. An early start, missing key, fuel change, duplicate, missing date or any other status earns zero. Report all exclusion groups. Also show the first reading from December 2027, with identical rules, separately.

Compare absolute errors in kW of 6,420,470 by stage, 9,002,976 using the pooled rate and 12,487,500 using the full schedule. Credit the stage approach only if it beats **both** alternatives strictly. A tie is inconclusive. Show gross starts separately, including new entrants, at the new ratings. They do not enter this score. The forecast covers all US uses and estimates commissioning, never turbine deliveries, generation or power dedicated to data centers.

## NOVEC data center demand at the July 2027 peak

Use the first annual [PJM Load Analysis Subcommittee](https://www.pjm.com/committees-and-groups/subcommittees/las) NOVEC presentation reporting July 2027 in the actual portion of its data center series as coincident peak MW. Save URL, publication and retrieval dates, page and byte digest. Check the metric, territory, actual-versus-forecast boundary and any restatement of July 2026 against the [2026 filing](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5b---novec.pdf#page=20). If the 2027 annual filing is missing, use the first comparable annual filing through December 2028. If none appears or the definitions no longer match, leave the outcome unknown. Keep further revisions as sensitivity checks only.

Compare absolute error of **2,555 MW** in the latest forecast against **2,316 MW** from continuing the last increase. The utility wins strictly above 2,435.5 MW. The baseline wins below, and a tie is inconclusive. No refitting, center-count adjustment or substitution of billing demand or contract MVA. Each forecast stands on its own.

## Can the national opening target itself be scored?

These two checks cannot validate the national target. Seek a US project cohort with service dates, phased capacity, gross openings and removals on consistent IT and whole-facility bases. Deduplicate phases by physical location, scope and owner. Record any later provider estimate with its vintage and definition. Keep Rystad's over-30 GW openings and SemiAnalysis's approximate 34 GW net IT change separate. A coverage or definition gap leaves the relevant national comparison unresolved.
