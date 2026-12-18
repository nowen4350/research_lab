# A late shipment

A buyer can wait, order a replacement, or expedite a shipment. Two observations are available before the decision. Checking the tracking feed costs **0.50** and calling the supplier costs **1.00**. Utilities and costs use the same invented units.

The [data](supply.json) describe three possible situations. A row gives the answers that would be observed if requested, plus the utility of each final decision. Weights sum to ten.

| Weight | Tracking | Supplier says | Wait | Replace | Expedite |
| ---: | --- | --- | ---: | ---: | ---: |
| 6 | Current | Shipped | 0 | −6 | −6 |
| 2 | Stale | Pending | 0 | 10 | −4 |
| 2 | Stale | Shipped | 0 | −4 | 10 |

These are assumptions for a decision problem. There are no real supplier records or empirical estimates.

From the repository root, compare the full decision tree with the choice after a stale scan.

```bash
python3 research/value-of-information supply --trace
python3 research/value-of-information supply --given tracking=stale --trace
```

After a stale scan the final two rows are equally likely. Replacing and expediting are each worth 3 in expectation. Calling distinguishes the two rows and is worth 10 minus 1. The net gain from the call is **6**. The tracking fee has already been paid.

See the [worked decision tree](../../concepts/when-to-ask.md) and the [policy comparison](../../research/value-of-information/).

For a test using observed timestamps, see [which departures deserve an update](../../research/transit/). That study scores an alert against the recorded arrival delay. The shipment example above supplies the separate assumptions needed to value actions that change an outcome.

The [shared vehicle example](../../research/early-warning/spillover.md) checks how changing the order of one delivery affects the other jobs. With a common deadline and one vehicle, moving the flagged job to the front can lower the total number of on-time deliveries.
