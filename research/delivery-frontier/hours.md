# A 1.17 GW average margin fails a 1 GW load

**Even a generous assumption about six turbines leaves a 1 GW addition short in 2,162 hours of 2025, including 97 of the 100 highest-demand hours.** Checking just the peak can also mislead. A 500 MW addition would fit in the single busiest hour and miss 65 of the top 100.

This is an experiment with the [TVA turbine study](grid.md) and a hypothetical constant load. The dates and output are observed. The ability to run harder is assumed. We cannot infer spare power elsewhere on the grid, what any data center received, or whether a utility could meet an additional contract.

## Keep existing production

We took all six units at Colbert and Paradise, the two new groups with a full 2025 record. Keep each hour’s gross output for its existing uses. Suppose **each unit can reach its own best full-clock-hour output of the year at any time**, even when off. Allow instant starts, fuel on demand, no outages, no station use or delivery loss on the increment and no reserve requirement. No other resources help.

The six individual highs sum to 1,397 MW. The plants produced 1.956 TWh over 8,760 hours. That leaves 10.282 TWh in the scenario, enough on paper for 8.760 TWh of extra consumption with **1.522 TWh left**. The average margin is 1,174 MW. Its minimum is 4 MW at 4 pm Central Standard Time on January 19.

The area demand peak was three days later, January 22 at 7 am. The six units averaged 806 MW for that hour. Subtracting from 1,397 gives 591 MW. Both annual energy and that single hour would clear 500 MW.

## Count every hour

| Constant addition | Hours short | Short in top 100 | Missing energy | Least ideal storage | Hours short with four hours of storage |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 MW | 56 | 10 | 2.83 GWh | 0.683 GWh | 6 |
| 250 MW | 262 | 32 | 25.22 GWh | 2.585 GWh | 18 |
| 500 MW | 811 | 65 | 158.53 GWh | 36.074 GWh | 278 |
| 1,000 MW | 2,162 | 97 | 854.32 GWh | 193.067 GWh | 1,121 |

The counts and missing energy use no storage. The final column gives each load four hours of energy at its own rating. We fill greedily from unused energy and allow unlimited charge and discharge rates. We count each hour with any unmet demand once. A 4 GWh store still leaves 551.80 GWh unserved on the 1 GW trace. A different rationing policy could change the count of affected hours.

**Change the assumption.** Allow only the six units’ highest simultaneous output, 1,393 MW, throughout the year. For 1 GW this yields 2,173 short hours and 197.691 GWh of ideal storage. Shifting unit times one hour either way still gives 97 misses among the top 100 under the first assumption. The 500 MW count moves to 61 or 68. The historical highs can be below a feasible engineering limit or above sustainable output. Neither comparison establishes physical availability.

## Reproduce the storage bound

Repeat 2025, allow any starting charge that repeats and spill extra supply freely. For hour $t$, subtract the extra load from the assumed remaining energy. With a nonnegative annual sum, the [storage theorem](storage.md) gives the exact ideal capacity as the largest cumulative deficit over a continuous interval, including intervals across year-end. A surplus hour within that interval helps recharge the store.

**The 1 GW result is mostly a winter problem.** The binding run spans 1,156 hours from January 6 at 6 am through the hour starting February 23 at 9 am. From the [monthly figures](hours.json), take the largest deficit ending at January’s end, **161.74334 GWh**, and add the largest deficit starting at February’s beginning, **31.32367 GWh**. Together they give **193.06701 GWh**. February as a whole has a surplus of 5.157 GWh.

The public check tries the worst interval inside each month and every ending segment plus intervening full months plus a starting segment. Here each segment is the largest deficit at the relevant boundary. A run longer than a year cannot improve on its remainder because a full year adds no deficit. The private check independently scans hourly balances twice, constructs a repeating dispatch and verifies that one kWh less fails. The [SQL cross-check](hours.sql) starts from the five original agency files and computes the worst cross-year deficit by subtracting the most favorable interval from the annual deficit. It checks eight values for the 1 GW case without the Python extracts. The [tests](test_dd_hours.py) enumerate all reachable integer charges on 3,905 small profiles.

[Studies.CurtailedStorage.firm_load_iff](../../proofs/Studies/CurtailedStorage.lean) applies to the hour totals as integers embedded in the reals, in kWh. It assumes lossless storage, unlimited rates, no other source and a repeating sequence. Lean proves the test. The arithmetic and the observations are checked separately. The resulting energy requirement is a lower bound for a more constrained store serving **the same trace**. Extra generation, imports, flexible computation or a nonrepeating horizon change the question.

## Measurement and replay

- The [source register](grid-files.json) supplies the 2025 [Alabama](https://api.epa.gov/easey/bulk-files/emissions/hourly/state/emissions-hourly-2025-al.csv) and [Kentucky](https://api.epa.gov/easey/bulk-files/emissions/hourly/state/emissions-hourly-2025-ky.csv) rows. CCT9–11 at plant 47 and PCC5–7 at 1378 contribute 52,560 unit-hours. Multiply [EPA gross MW by the operating fraction, pp. 35–36](https://www.epa.gov/sites/default/files/2018-06/documents/ecmps_emissions_reporting_instructions.pdf#page=35). No operating time is missing. There are 1,524 partial hours. All 2,190 unit-day sums equal EPA’s daily totals exactly. This checks the conversion against the same reporting system.
- Rank [EIA-930](https://www.eia.gov/electricity/930-content/about.html) adjusted demand for the entire TVA balancing area. Convert hour-ending UTC to hour-starting fixed Central Standard Time by subtracting seven hours. Use later times first for ties. Nothing here identifies which customers were served.
- We chose the years, loads and sensitivity checks retrospectively. For a field test obtain dated unit availability, station use, firm delivery and reserve obligations and other customers’ hourly loads. A tighter envelope can only increase the required storage at fixed demand. A measured expansion elsewhere could erase the deficit.
- We searched both local abstract indexes on December 24, 2026 using the [same snapshots](bids.md#search-and-replay) over all years, newest eight per request. The four queries below returned 3, 3, 0 and 0 results. None supplied the unit-hour records. The [earlier hourly study](../data-centers/hourly.md) provides the comparison without curtailment.

```text
"data center" "hourly" "storage"
"storage capacity" "residual load"
"energy storage" "cumulative deficit"
"Tennessee Valley Authority" "reserve margin"
```

Run `uv run --locked --offline python research/delivery-frontier/dd_hours.py` on the monthly summaries. Add `--check .local/delivery-frontier/v1` for the three private extracts and [two data definitions](hours-files.json). [Code](dd_hours.py) · [Full replay](README.md#replay).
