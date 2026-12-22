# Can industry peers recover unobserved inputs?

## Decision and budget

Before reading the inputs to a new product, a researcher can check five leads. Predict the presence of product inputs recorded in the [USLCI inventory](../../data/collections/uslci-v1.json). The investigator already knows the broad graph totals, one concrete pipe example and the output category counts. This is a new split of familiar data. It tests recovery within one inventory. Shared documentation and assumptions can make this easier than transferring to a new manufacturer.

## Population

Use the [SQL definition](inputs.sql) for 12 manufacturing subsectors covering wood, paper, plastics, nonmetallic minerals, metals, machinery, electronics and other durable goods. Take one unit process per distinct reference output flow, choosing the lowest process ID. Include processes with empty eligible input sets. Hold out an output when the SHA-256 of `inputs-1/` followed by the output flow ID, interpreted as a big-endian integer, is divisible by three. Do not use the held-out input identities, amounts, count, name or provider to fit, select or rank.

One target is a documented positive, non-avoided, non-reference input product, identified by flow, property and unit group. Repeated exchanges of one triple count once. Only training triples can be predicted. Report unseen positives and empty lists. Absence means unrecorded here. It cannot establish physical impossibility. The flow vocabulary and industry coding are as released.

## Forecasts

Predict every training triple for each test product. Use the global training fraction, the four-digit industry fraction (global fallback), and a beta-binomial mean with four pseudo-observations at the global fraction. Include strengths one and sixteen as sensitivities. This is empirical smoothing. The focal industry contributes to the global mean. Keep each probability separate because several inputs can occur together. Ties sort lexicographically by triple.

Use 199 negative controls. Permute whole training input sets among training products, preserving industry sizes and the global marginal rates. Refit the strength-four model each time. Commit the [protocol](input-protocol.md), code, tests and forecast digest before reading test inputs. The digest includes the ordered vocabulary, product split, policy names and predictions including permutations.

## Test

The primary loss per output is the sum of squared probability errors over the training vocabulary. An unsupported test-only triple would add one to every method and cancels in differences. A smaller sum is better. Support requires a negative upper endpoint on **both** paired 95% intervals for strength four minus global and strength four minus unpooled industry. Use 2,000 percentile draws resampling whole four-digit test industries with replacement, keeping forecasts fixed and equally weighting products within each draw. Show the number of clusters. Intervals are descriptive for this split, particularly with few industries. Expect a gain against global and uncertainty against industry.

Secondary checks include top-five hits divided by five, recall across all positive links, the share of products without any lead of probability at least 0.5, precision among all such leads, calibration bins, the permutation rank, the electronics subset (334), and a comparison excluding test products whose entire typed input set duplicates a training set. No result here estimates the quantities, costs, sites or vendors. Capacity, substitution and stock conservation need separate observations.
