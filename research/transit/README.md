# Which departures are worth checking?

See the [December 2014 transfer test](switches.md) and [ten later Decembers](years.md) for frozen predictions.

A dispatch desk can buy updates for a quarter of the flights on each day's schedule. Can a rule learned on other routes tell the desk **which flights to check**? Compare buying updates at random, looking where an alert decision is close and estimating the expected improvement in that decision.

[Protocol](protocol.md) · [Question](../../frontier/questions.md#supply-external) · [Aggregate scores](results.json) · [The original synthetic shipment](../../data/supply-chain/) · [A different test with replication data](../replication/)

**Updates helped, but the rule for choosing them failed its test.** With 1,703 slots, the predicted-value rule saved 8.92 points per 100 scheduled services over the schedule alone. Checking the decisions closest to changing saved 10.03. Random checks saved 7.00 on average. The value rule beat random in only **two of eight** destinations, short of the six required.

The source has real movements and delays. We invented the desk, information constraint and costs. We can score whether an alert would have matched the eventual delay. Effects on travelers, vehicle allocation and subsequent delays are outside this comparison.

## What the model predicted

We [defined the test](https://github.com/nowen4350/research_lab/commit/b88705e6781583ada1a64a312de04183257127c8) and [froze the choices](https://github.com/nowen4350/research_lab/commit/c6993219e621d0da2150b3bde782b9b141c98d87) before grading. With private inputs installed, `just verify-transit` replays them. `python3 research/transit/dispatch.py --check` verifies just the [commitment](commitment.json) without opening test observations.

Train on 211,430 flights from January through October 2013. Test on December flights from New York area airports to eight previously excluded destinations. The desk buys a departure update for a quarter of the schedule each day, rounding down. An alert forecasts arrival at least 15 minutes late. A false alarm costs 1, a miss 3 and a slot 0.05, even if the signal fails. A default alert therefore needs a predicted delay probability above 25%.

| Selection rule | Predicted saving per 100 | Actual saving per 100 | False alarms | Misses | Break-even price per slot |
| --- | ---: | ---: | ---: | ---: | ---: |
| Largest predicted saving | 9.69 | 8.92 | 1,268 | 902 | 0.409 |
| Closest to the alert threshold | 9.46 | 10.03 | 1,477 | 807 | 0.454 |
| Uniform random slots | 7.06 | 7.00 | 1,391.52 | 904.77 | 0.332 |
| Schedule alone | 0 | 0 | 1,722 | 983 | — |

Random counts average over every possible daily allocation. Break-even holds the selections and decisions fixed. The schedule lost 68.13 points per 100. Always alerting cost 63.19 and always waiting cost 98.45. Giving **every** flight a slot exceeded the budget and cut loss to 39.93. The simple rule of flagging every departure at least 15 minutes late cost 40.27 with that same unlimited feed.

## How far did it transfer?

The value rule saved **1.92 points per 100** over random. The gains came from Boston (+14.34) and Denver (+19.29). It lost in the other six destinations. Dropping one day at a time left the overall advantage between 1.69 and 2.13. Dropping one destination gave **−0.60 to 3.58**. Leaving Boston out reversed the result. These checks retain the original assignments. Flights share weather, schedules and carriers.

Of 6,856 scheduled services, 254 lacked a departure delay and 20 more lacked an arrival delay. We scored 6,582, including 2,250 late arrivals. All 6,856 contributed to the denominator and budget. Trying both outcomes for each of the 20 missing arrivals gives a paired advantage over random of **1.88 to 2.01**. The deficit against the close-call rule stays at 1.11. Neither bound covers the 254 missing departures.

## Which choices mattered?

This breakdown is **exploratory**. The targeted rules agreed on 1,120 reservations. They disagreed on the other 583 slots each.

| Flights selected by only one rule | Predicted points saved before fees | Observed points saved before fees | Alerts added (late) | Alerts withdrawn (late) |
| --- | ---: | ---: | ---: | ---: |
| Predicted value only | 243.16 | 170 | 0 (0) | 378 (52) |
| Close calls only | 227.35 | 246 | 73 (59) | 147 (16) |

The first set saved 326 false alarms but added 52 misses, worth `326 − 3 × 52 = 170`. In the second, raising new alerts alone saved `3 × 59 − 14 = 163`. Counting how often a decision changes would have favored the first set. **The direction and correctness of the change mattered.**

Across the full test the value rule produced 209 fewer false alarms and 95 more misses than the close-call rule. Their choices would break even at `209 / 95 = 2.2` points per miss. The agreed price was three. Changing that price when fitting the policies would be a separate experiment.

The next test should predict the value of **raising** and **withdrawing** alerts separately on a new year. Keep the original costs and require transfer across routes. The archive alone cannot show how a dispatcher would act.

## Find the inputs

On arXiv snapshot `reading-04566c8439fd6f69`, `lab-papers --json search '"flight delay*" prediction' --scope abstract --source arxiv --limit 10` found 21 records. [Queue up for takeoff](https://arxiv.org/abs/2507.09084) motivated checking transfer across networks. Here we hold out destinations and a later month within one network, with a different model and a decision budget. This search excludes work absent from the local index and papers using other terms.

We verified the [flight data and license](https://cran.r-project.org/web/packages/nycflights13/index.html), [extraction from US transportation records](https://github.com/tidyverse/nycflights13/blob/2d67fceeb80b415ee8ba6d4b50bb0cb49c961a92/data-raw/flights.R) and [Bureau of Transportation Statistics definitions](https://transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ). The [protocol](protocol.md) records the split, timing of each field, planned checks and required result before scoring.

## Reproduce from scratch

Run from the repository root. Only the conversion step needs the isolated R file reader. Omit `--download` if the pinned 4.3 MB table is already at `.local/transit/flights.rda`. The [converter](flights.py) saves the training counts, evaluation schedule, two observations and their hashes separately. [Dispatch](dispatch.py) uses the counts and schedule to choose the slots and records the hashes supplied by the converter in the commitment.

```bash
umask 077
uv run --no-project --python 3.12 --no-build --script research/transit/flights.py --download
python3 research/transit/dispatch.py
python3 research/transit/dispatch.py --check
just verify-transit
```

The [scorer](alert_scores.py) verifies the forecast before reading any observation and checks each file against its precommitted hash. Run `uv run --locked python -m pytest -q research/transit` for synthetic checks of all possible response rules, reservation subsets and missing labels in small examples. A separate DuckDB calculation from the R table matched all eight policy losses and all 23 route contrasts to six decimal places.
