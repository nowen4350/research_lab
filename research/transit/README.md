# Which departures are worth checking?

A dispatch desk can buy updates for a quarter of the flights on each day's schedule. Can a rule learned on other routes tell the desk **which flights to check**? Compare buying updates at random, looking where an alert decision is close and estimating the expected improvement in that decision.

[Protocol](protocol.md) · [Question](../../frontier/questions.md#supply-external) · [The original synthetic shipment](../../data/supply-chain/) · [A different test with replication data](../replication/)

The source has real movements and delays. We invented the desk, information constraint and costs. We can score whether an alert would have matched the eventual delay. Effects on travelers, vehicle allocation and subsequent delays are outside this comparison.

## What the model predicted

Before grading, the [frozen decisions](commitment.json) predict savings of **9.69 points per 100 scheduled flights** over using only the schedule. The model expects 9.46 for checking the closest calls and 7.06 for random checks. These predictions include the cost of checking. The difference between the two targeted rules is small.

With the private inputs present, run `python3 research/transit/dispatch.py --check` to reproduce the assignment without opening test observations.

## Find the inputs

On arXiv snapshot `reading-04566c8439fd6f69`, `lab-papers --json search '"flight delay*" prediction' --scope abstract --source arxiv --limit 10` found 21 records. [Queue up for takeoff](https://arxiv.org/abs/2507.09084) motivated checking transfer across networks. Here we hold out destinations and a later month within one network, with a different model and a decision budget. This search excludes work absent from the local index and papers using other terms.

We verified the [flight data and license](https://cran.r-project.org/web/packages/nycflights13/index.html), [extraction from US transportation records](https://github.com/tidyverse/nycflights13/blob/2d67fceeb80b415ee8ba6d4b50bb0cb49c961a92/data-raw/flights.R) and [Bureau of Transportation Statistics definitions](https://transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ). The [protocol](protocol.md) records the split, timing of each field, planned checks and required result before scoring.

## Reproduce the forecast from scratch

Run from the repository root. Only the conversion step needs the isolated R file reader. Omit `--download` if the pinned 4.3 MB table is already at `.local/transit/flights.rda`. The [converter](flights.py) saves the training counts, evaluation schedule, two observations and their hashes separately. [Dispatch](dispatch.py) uses the counts and schedule to choose the slots and records the hashes supplied by the converter in the commitment.

```bash
umask 077
uv run --no-project --python 3.12 --no-build --script research/transit/flights.py --download
python3 research/transit/dispatch.py
python3 research/transit/dispatch.py --check
```
