# Does an expected cost advantage help predict the outcome of a threat?

27 December 2026 UTC. This is a retrospective transfer test. Freeze the code, inputs, five predictions and a digest of every forecast before computing test outcomes. The target is a recorded change in conduct in an already observed dispute. No forecast of initial disputes, violence or which government should impose sanctions.

## Exposure before the lock

I read the [TIES](https://sanctions.web.unc.edu/) manual and project description, [China TIES](https://github.com/Trade-War-Lab/China-TIES) documentation, the list of columns and distributions of start years, issue, institution, threat, commitment, participating countries, data coverage and anticipated costs. The global workbook contains 1,412 cases. Before excluding secondary senders, 571 post-1989 threats have neither a Chinese primary sender nor China as target. I saw some names from the China narratives directory, repeated IDs, and differences between the published and downloaded case counts. I have general knowledge of past trade disputes and the [lab’s Taiwan comparison](../leverage/pressure.md).

I have not examined distributions of imposition, final outcome or tests of our model on these files. The records contain both predictors and outcomes, so this cannot be blind. The people coding anticipated costs had hindsight. They may also infer a weak threat from a weak response. The timing of public information is unverified.

## Rows

Use the TIES version 4 workbook, including only rows with threat = 1. Assign every row with country code 710 as primary sender, other named sender or target to a separate China check regardless of start year. Of the remaining threats use starts before 1990 and known terminations in 1945–89 to train. Use starts in 1990–2005 as the **world test**. Leave earlier late-ending or undated cases out of training. Do not update after training.

Separately test on both [China TIES files](https://github.com/Trade-War-Lab/China-TIES), all years. For China as a sender require a threat and distinguish China as primary (710) from other or missing primary codes. For China as target use the threat field. Count rows, including repeated identifiers. Check the repeated-ID sensitivity by retaining only unique IDs within each file after scoring. Do not combine China files with the global workbook as independent replications. Record coverage of China-to-US and US-to-China dyads even if too small to score. Keep files as found, including missing fields and the row with missing start year. The CES target file names states. Map only the exact trimmed value United States to the US primary-sender flag there.

Use three binary endpoints. The primary endpoint is partial or complete target acquiescence at either stage, final outcomes {1,2,6,7}. The second adds negotiated outcomes {5,10}. Each other recognized code in 1–10 counts zero. Anything else is unscored. The third endpoint is imposition following threat as reported in the imposition field (0 or 1), irrespective of final outcome. Missing or malformed labels are unknown for that endpoint. No stage-specific outcome or actual cost may enter the forecasts. Unknown is never a coded rejection.

## Predictions from training cases

Forecast each endpoint separately on every test threat including those with missing responses. Use a common nested sequence with pseudo-observation counts chosen here. These are predictive shrinkage rules reusing the earlier table at each level, not independent prior studies or an inferred distribution over model specifications.

1. Start at (training positives + 1)/(scored training rows + 2).
2. Update on whether primary issue = 13 (trade practices) with 16 pseudo-observations at the previous rate.
3. Split within that cell by US primary sender and institution = 1 with 12 pseudo-observations. Missing flags count as false. This gives the context forecast.
4. Split again on whether both anticipated cost fields are in {1,2,3} with 12 pseudo-observations. This is the comparator that controls for **coverage**.
5. If both scores exist, split again on whether anticipated target cost ranks above sender cost with 12 pseudo-observations. Otherwise keep the previous forecast. This is the pressure prediction. Do not treat ordinal differences as dollar amounts.
6. For global TIES only, split that last cell on stated sender commitment (1, 2, 3 or unknown) with 12 pseudo-observations. This is an additional check on talk, after expected costs. The CES version of commitment is not assumed comparable.

Each update uses the original scored training rows matching the entire prefix, with the pseudo-count weighted mean. No new terms for target identity. Record exact probabilities, training counts and row order in a private digest, with a public aggregate replay. The information set is an approximation to the point of a threat. Enforcement, reaction and selection into a public record can all be strategic.

## Five calls

Use average squared probability error on exactly the same scored threats for each comparison. A gain is the comparator's loss less the contender's. A strict improvement must be positive. Primary thresholds are judgments.

1. For world acquiescence, pressure beats coverage by at least 0.001.
2. For world acquiescence, the direction holds on both trade and non-trade threats, strictly in each.
3. For world imposition, adding stated commitment beats pressure by at least 0.002.
4. For China as primary sender, pressure beats coverage on acquiescence.
5. For China as target, pressure beats coverage on acquiescence.

An empty scored cell is unresolved. Keep all misses. For every group report both the known-outcome score and the full-row range allowing each unknown outcome either value. Check how changing the negotiated-outcome convention, endpoint or population affects any conclusion. After scoring, examine country clustering, direct bilateral support, imposition selection, crisis types and possible model improvements only as exploration. Nothing here identifies a causal price of dependence or whether a specific threat would be lifted on compliance.
