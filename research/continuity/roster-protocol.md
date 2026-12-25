# How often would an agreement need to be renewed with a different roster?

**Prediction.** Last year’s exact continuity improves prediction of next year’s exact continuity over knowing whether there is more than one recorded opponent.

We inspected UCDP 26.1 coverage, names and codes, yearly party counts including 2025, overlap across files, total locations with several organizations, and the [mine comparison](sectors-protocol.md). We have not joined location rosters across years. This is a historical test of identifiers. We do not observe agreement, intentions, actual membership, recognition, name continuity or control over production.

## Prediction and comparison

1. Form one set of all distinct side B organization IDs by conflict location code and year from the UCDP dyadic file, types 3 and 4. Split multiple location codes across locations. Include every location with a nonempty set in year t, 1947–2024. Treat absence from these records as an empty recorded set. Unit weight per location-year, counting repeated places once a year.
2. Predict whether the identical, nonempty set is recorded in t+1. Baseline stratifies on one versus at least two distinct IDs at t. Additional indicator equals one if the set is identical to t−1. Estimate each probability from successes plus one divided by observations plus two using target years up to 2014. No refits. Compare mean squared errors for targets 2015–2025.
3. Pass for strictly lower error with the extra indicator. Fail otherwise. Leave open with fewer than 100 test cases in total, 10 distinct test locations, or five training and five test cases in any of the four cells. Show cell counts, fitted rates, sign after deleting each location, equal-place weights and whole-place resampling. Repeated observations are dependent.
4. Separate complete absence in the next year, a disjoint successor set, partial overlap and identical sets. Count cases satisfying retention of all initial members versus any one and cases with an entrant. Repeat the forecast comparison only among observations with a nonempty recorded set in t+1, refitting on such training rows. This conditions on a future event and is diagnostic only. Also report three-year retention, requiring the original IDs throughout and using only years with complete follow-up.

An ID dropping out may be good news, bad news, a reporting change or a coding change. It is not evidence for or against peace. Do not rank named actors, locations or facilities.
