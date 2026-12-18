# Can we predict which delay updates to buy?

## Two decisions

1. Before service on a given day, reserve a feed for exactly one quarter of scheduled flights, rounding down. The desk has the schedule, origin, destination and distance. It sets the default alert for each service and the response to every possible departure signal. Only a reserved feed reveals the delay at actual departure. No departure notification, live clock at departure or other indirect measure of that delay goes to an unmonitored prediction.
2. Predict whether the arrival will be **at least 15 minutes late**, using the contingent choice for a monitored departure and the precommitted default otherwise. Pay one point for a false alarm, three for a missed delay, zero for a correct decision and 0.05 per reserved update. Charge the fee even if a signal never arrives. Costs are illustrative. A cancellation alert is a different task.

This tests an information constraint on historical logs. The day roster is reconstructed from an archive. We assume it was known before service and that the reported departure delay could have been read before arrival. The file cannot establish either operational timing or the effect of sending an alert. Never count a reroute, delivery saved or patient outcome.

## Input and separation

Use the [CC0 release of nycflights13](https://cran.r-project.org/web/packages/nycflights13/index.html) 1.0.2. Pin [the R table](https://github.com/tidyverse/nycflights13/blob/2d67fceeb80b415ee8ba6d4b50bb0cb49c961a92/data/flights.rda) by SHA-256 `30252b3d787e832c1f7c9cb5adf270ea595f54e5dcb1d96778463a58ff79e714`. The package [maps the original fields](https://github.com/tidyverse/nycflights13/blob/2d67fceeb80b415ee8ba6d4b50bb0cb49c961a92/data-raw/flights.R) from the [BTS reporting carrier series](https://transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ). Use the supplied signed delays, avoiding clock subtraction across time zones or midnight.

Before choosing the split, we inspected field types, row counts, schedule uniqueness, destination volumes and departure data availability. No arrival outcomes were tabulated or used to choose policies. This is a retrospective test on public historical data.

- Identify a scheduled service by `MMDD/origin/destination/carrier/flight/HHMM` using the scheduled local departure, zero-padding month, day, hour and minute. Flight number is a decimal integer. Reject duplicate IDs. Always sort by this key before writing partitions. Source row order depends on actual departure and may leak information.
- In December 2013, order destinations by decreasing number of scheduled rows, then decreasing airport code. Take ranks 1, 4, 7, 10, 13, 16, 19 and 22. These are ATL, ORD, BOS, PBI, DFW, DEN, BNA and PHX. The test covers **6,856 scheduled flights, 23 origin–destination routes and 31 days**. Reserve 1,703 updates overall.
- Fit once on January through October, excluding **every flight** to those eight destinations. This leaves 211,430 rows, 198 routes and 96 destinations. November gives a buffer between the periods. Exclude all other rows of the 336,776. Do not use evaluation outcomes, earlier flights to these destinations or December flights to other destinations for training.
- The converter writes training counts, the test schedule, the test departure bins and the test arrival indicators separately. Forecasting reads only the counts and the schedule. Commit this protocol, then commit code and a digest of every choice and possible response **before** scoring. Require exact regeneration and a digest match before opening either test observation file. Keep downloads, row-level partitions, forecasts, decisions and labels private.

**Clarification before forecasting.** The [original plan](https://github.com/nowen4350/research_lab/blob/b88705e6781583ada1a64a312de04183257127c8/research/transit/protocol.md) named the destinations but left the direction of the airport code tie unspecified. RDU and DEN both have 633 scheduled rows. Decreasing code puts RDU at 15 and DEN at 16, preserving the original list and all counts.

## Model and selection

The schedule context is origin (EWR, JFK, LGA), scheduled local hour (before 10, 10–13, 14–17, 18 onward) and distance in miles (below 600, 600–1,499, 1,500 onward). Use five bins for departure delay in minutes, below 0, 0–4, 5–14, 15–29 and 30 onward. The target uses the [BTS 15-minute convention](https://transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ) on arrival delay.

Count eleven categories within each context. Ten are the combinations of departure bin `s` and arrival label `y`. The last is unavailable, meaning either delay was missing. Let `n` be the scheduled count in a context and `N` the training count. For each category `i` smooth the local counts toward the pooled distribution using 100 flights of prior weight.

$$
w_i = n_i + 100 \frac{N_i + 1/2}{N + 11/2}.
$$

This empirical prior reuses the training data. Its strength is fixed by design. Write `a` for total on-time weight and `b` for total late weight, excluding unavailable rows. The better default costs `R(a,b) = min(a, 3b)` in weighted mistakes. Alert if `a < 3b`. A tie means wait. Apply the same rule to the pair of weights within each observed bin. The predicted gross saving per scheduled flight is

$$
g = \frac{R(a,b) - \sum_s R(a_s,b_s)}{n+100}.
$$

The unavailable category contributes no error to either action, but still occupies a slot. The formula gives the expected benefit of one update, averaging over its possible answers. It can be zero even if the arrival time is quite uncertain.

| Policy | Reservations on a day with `m` scheduled services | Alert |
| --- | --- | --- |
| Value | Top `floor(m/4)` by decreasing `g` | Bin rule when selected, default otherwise |
| Random | Uniform subset of the same size | Same |
| Near | Same number, closest `b/(a+b)` to the 0.25 decision threshold | Same |
| Schedule | None | Default |
| Wait | None | Never |
| Alert | None | Always |
| All | Entire schedule | Bin rule |
| Simple | Entire schedule | Departure at least 15 minutes late |

All and simple exceed the budget and measure the effect of relaxing it. For value and near, break ties by ascending SHA-256 of the UTF-8 string `transit/1/` plus the service key. For random, calculate exact expected costs. Each scheduled row has inclusion probability `floor(m/4)/m` and the loss is additive, so no random samples are needed. Compare exactly before rounding.

## Scoring and checks

- Compute errors only when both delays are recorded. Count flights missing a departure separately from those with departure but missing arrival. Keep reservation fees for both. Do not assign causes to missingness. Divide total points by **all scheduled test rows** and report per 100. Show alerts, misses, false alarms, changes from default, predicted and realized net savings relative to schedule and break-even fee at fixed choices for the three budgeted policies.
- **Primary contrast** is random loss minus value loss, including fees. Call buying the targeted feed worthwhile here if it beats schedule. Advance the ranking rule only if it beats schedule, random and near overall **and** beats random within at least six of eight destinations. Report all three comparisons even if the first fails.
- Keep choices fixed for the eight destination comparisons, for each origin–destination breakdown, and when deleting a day or destination. Show how much the primary contrast can move. For departures with missing arrival, also bound each policy contrast against value by trying both possible labels on each such row, pairing the label across policies. Rows without a departure stay outside the alert decision. These are sensitivity checks. Weather, carriers and the calendar can create strong dependence. The 6,856 flights are not independent experiments.
- Report the primary result even if simpler methods win. Check exact expected random loss against all subsets on a small example. Verify that prediction files are invariant to changes in the held-out observations. Use fresh data to test a revised policy.
