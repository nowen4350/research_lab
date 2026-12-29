# A repeated answer follows the applicant

[Main comparison](filing-signals.md) · [Protocol](filing-pool-protocol.md) · [Prediction lock](filing-pool-lock.json) · [Scores](filing-pooling.json) · [Attachment archive](filing-remainder.json)

Repeated applicants give unusually similar answers about other sources. In a fresh test, grouping statements by applicant substantially improved their joint prediction. Grouping by ten-digit product made it worse. Earlier answers from the same name helped predict later answers, including on another list. They did little for predictions of the agency decision.

## The last unread first filings

After scoring the [earlier comparisons](filing-answers.md) we knew the disposition of every posted request. Of 2,869 initial List 1 filings, the first study had attempted 737, the replication another 1,245, and the pilot accounted for one. The previously unopened 886 covered 533 names, 459 codes and 189 grants. This remainder is selected. In particular the replication had taken the other initial applications from codes with both decisions among them. The target here was their **statements**, conditional on being in the remainder. We committed the [joint prediction rule](filing_pool.py) before requesting any of these PDFs.

There were 311 HTTP 403 responses and one oversized attachment. Of 574 PDFs, 198 lacked the fields, four were incomplete, and 13 more failed the code check. The remaining 359 met the primary definition. All 359 survived excluding repeated PDF byte sequences within the sample and against the earlier archives. Of these, 217 reported no comparable source in either the US or third countries.

The three models make exactly the same **marginal** prediction, π = 188/297 from the first sample. Independence uses that number for every answer. The competing joint rules draw a statement propensity once per name or once per ten-digit code. Each propensity has a Beta(π, 1−π) prior. Thus the second answer in a group is predicted to resemble the first. This is a statement about dependence even when the filings are simultaneous.

| Grouping | Distinct groups | Repeated groups | Groups disagreeing | Pairs disagreeing | Loss per readable document |
|:--|--:|--:|--:|--:|--:|
| Independent | | | | | 0.67290 |
| Same ten digits | 244 | 59 | 37 | 154 / 316 | 0.70700 |
| Same name | 248 | 54 | 9 | 26 / 329 | 0.56325 |

The [joint score](filing_pool_score.py) integrates the probability of each exact assignment, including singleton groups. Counts alone would give a different likelihood. The name rule gains 0.10965 nat per filing over independence and 0.14374 over code pooling, above the 0.01 thresholds. The smallest gains after dropping one name were 0.09355 and 0.12108. After dropping any one heading they were 0.09889 and 0.13071. Trimming legal suffixes and punctuation leaves the losses unchanged. Multiplying both prior parameters by ¼ or 4 keeps the order. So do the domestic and third-country comparisons separately.

An exploratory [permutation check](filing_reporting.py) fixes exactly how many claims appear on each code and shuffles which of its applicants made them. None of 3,999 shuffles matched the actual name gain. The 2.5th and 97.5th percentiles were +0.0127 and +0.0602. In reverse, preserving each name's claim count, 2,121 of 3,999 shuffles matched or exceeded the observed code gain. These checks use seed 3012018 and require exchangeability within the shuffled groups. Differences in articles, counsel, financial exposure or filing practices could drive the name effect.

The finding **does not extend automatically to the unreadable forms**. Encode each of the 527 missing answers as a shared binary decision in its name and product groups. A group can select one of the possible completed positive counts with its corresponding log probability. Enforce consistency with the missing decisions and optimize the loss difference in both directions. A mixed integer solve with a checked feasible assignment at each end gives sharp gain bounds −0.2080 to +0.3156 versus product pooling. Versus independence the separable bounds are −0.0699 to +0.2026. Small exhaustive tests check both calculations. Missing attachments might never have contained such answers. These are hypothetical completions.

### Could the form itself produce this pattern?

The [independent field audit](filing_integrity.py) reads literal Yes or No text in the PDF widgets’ normal appearance streams. It recognizes 2,640 of 2,792 fields on all linked first applications with zero conflicts against the native values. Both labels agree on 1,055 List 1 and 264 List 2 applications. We cannot independently confirm the other appearances. This compares two representations stored in one document.

In the fresh sample, restricting to 329 applications with both labels confirmed still gives name loss 0.57608 against code loss 0.70660. The blank form has empty default entries. Some filled PDFs store “No” as the reset value in both widgets. That property need not indicate what a user first saw or intended. Among the 245 with those reset values, the corresponding losses are 0.57877 and 0.70854. Among the other 114 they are 0.53323 and 0.67083. Permuting within exact code and default category, none of 3,999 draws matches the observed gain of name pooling over independence. These post-score checks cannot distinguish shared drafting from persistent differences in sourcing.

## What a previous posting tells us

The locked individual forecasts used only strictly earlier dated answers from the original 737-member sample. With s positive answers in k such postings the probability becomes (π+s)/(1+k). One history uses the same name at other codes. The other uses other names at this code.

| Fresh risk set | n | Fixed rate | Name history | Other names at code |
|:--|--:|--:|--:|--:|
| All readable | 359 | 0.67290 | 0.61302 | 0.67180 |
| Earlier same name | 64 | 0.66170 | 0.32581 | 0.71026 |
| Earlier other name at code | 54 | 0.70965 | 0.68001 | 0.70231 |

Only 29 names supplied the overlap in the second row. Ranking AUC there was 0.928. This exercise uses a fixed retrospective training rate. A separate chronological check replaces it with (1 + earlier positives)/(2 + earlier linked forms), using all strictly earlier List 1 forms as history for each of the 280 readable List 2 first filings. This was designed after seeing the results. No future statuses enter those probabilities.

* Earlier statements exist for 65 filings by 45 names. On those filings name history scored 0.4119 against 0.7508. Across all 280 it scored 0.5624 against 0.6410. Requiring postings at least eight days apart retained 63 overlaps with losses 0.4199 and 0.7507.
* Requiring history on a different two-digit chapter retained 38 filings by 27 names. The corresponding losses were 0.5848 and 0.7364. Requiring history before List 2 opened left just **four** filings by three names. The useful observation time is often late.
* Using only earlier List 2 filings, 18 had same-name history. On all 280, name history scored 0.6407, other names at the same code 0.6713, and the running rate 0.6579. The two lists have disjoint product menus.

Do earlier statements help forecast **approvals**? In another retrospective test, fit on all first List 1 postings and predict all 737 List 2 first postings. At each posting, add to the original timing and history control indicators and log counts of earlier readable statements by that name and other names at that code. In training use List 1 alone. For testing allow both lists' earlier postings. The resulting approval loss is 0.61674. Also include the change in the statement probability from the running baseline. Adding the applicant's change gives 0.62083, rivals' change 0.61492 and both 0.61895. Within List 2 alone, adding both moves 0.61534 to 0.61522. The activity-only control scores 0.60728. Availability on our public channel can differ from the sequence available to the participants.

## How much is left after controlling for the applicant?

Combining disjoint attempts now covers all first postings except the two pilots. The scope includes successful and unsuccessful requests. We recover 1,116 of 2,868 List 1 reports and 280 of 736 List 2 reports. In the full linked List 1 set, 195 of 721 reporting no alternative won, against 73 of 395 others. Within codes the odds ratio was 2.71 (1.62–4.67) on 381 documents in 76 informative codes. Within names only eleven groups were informative, with odds ratio 2.65 (0.68–12.90). A largest-to-smallest linkage ratio of 1.686 across answer and decision cells already allows the unconditional List 1 sign to reverse. These are supplementary estimates using the [earlier definitions](filing-answers.md#predicting-statements-from-decisions).

What if we condition on both name and exact product? Build a bipartite graph on the 720 names and 621 codes with **1,396 linked first filings**. Orient a positive answer from name to code, a negative one from code to name. An answer can vary under fixed totals on both sides exactly when its edge lies on a directed cycle. Reversing a cycle preserves totals. Conversely, differences between two assignments preserving all totals are balanced at every vertex, so decompose into cycles.

Only **four** edges can change, and all four concern denials. The count of positive answers attached to grants is fixed. In a conditional logistic model of the statement with additive name and product effects, the grant coefficient therefore cancels from the entire conditional likelihood. This is a precise limit of the matched data even though the one-way product comparison replicated. There are zero mutable edges on List 2. The simple name alias rule still leaves four across both lists. Replacing codes by four-digit headings frees 93 edges at the cost of comparing different products. The [graph implementation](filing_measurement.py) is checked against every assignment on a small network with parallel edges.

The [reverse test](filing-margins.md) fixes applicant and product **grant** totals. There is only one possible decision assignment on these linked first filings. Even reading all 2,270 delivered first PDFs could raise this number only to 12. When inaccessible records also enter, changing just four hypothetical statements can reverse the adjusted sign while retaining every one-way table of decisions and answers. The large one-way odds ratios cannot settle this question.

## An adverse model of private difficulty

The [new game](filing_private.py) retains the [earlier costs, screening and spillovers](filing-model.md#entry-and-screening). Within a code, each potential applicant draws its own type with probabilities pᵢ, observes its difficulty and filing cost, and knows the common market activity. Let aᵢ denote its success chance conditional on filing. For G expected successful applications and Λ expected filings,

    λᵢ = M pᵢ min(1, 2 hᵢ aᵢ exp(−ρG))
    G = Σ λᵢ aᵢ        Λ = Σ λᵢ.

Only the high type can reach the participation cap. Solve both possible equations G = B + A exp(−ρG) and take the smaller root, since the supply of high filings is the minimum of the two branches. Poisson splitting gives mark probability G/Λ and high share λ₁/Λ. When neither type reaches the cap, M and exp(−ρG) cancel from both ratios. The analyst can learn about activity and learn nothing more about mark probability. This invariance holds across the three activity levels to 10⁻¹² on 399 of 413 List 2 codes. Updating changes mean approval loss by less than 0.00001 nat.

**Exploratory forward comparison.** Fit the new law on List 1 using the same penalty. List 2 filing loss worsens from 0.46373 to 0.46766. Approval loss improves from 0.64042 to 0.60622, 0.00975 ahead of the designated control and only 0.00106 ahead of activity. Deleting a heading moves the latter gain between −0.00483 and +0.00667. The predicted number of name–code pairs falls from 1,326 to 917, still above 737. The event of any successful first post improves from 0.38583 to 0.35299.

A stronger [statistical countercheck](filing_hurdle.py) models occurrence by the activity logit, further names given occurrence by a Gamma–Poisson regression, and grants by a shared beta propensity within a code. Its mean is the activity approval logit, and its precision 6.69 maximizes development likelihood with that mean held fixed. The unit for the joint loss is one eligible code's **entire** count and ordered vector of grant marks. The two marginal losses cannot simply be added to get this score.

| Joint prediction | List 1 fitted | List 2 |
|:--|--:|--:|
| Common difficulty | 2.22813 | 2.48682 |
| Statistical intensity and grant mixture | 2.11760 | 2.44217 |
| Independent difficulties | 2.12512 | 2.38150 |
| Activity hurdle, independent grants | 2.07483 | 2.40749 |
| Activity hurdle, clustered grants | 2.04439 | 2.38265 |

The last challenger almost erases the private game's held advantage. Across headings the latter wins 28 of 70. Its gain changes from +0.00116 to −0.11615 when headings get equal weight. The 95% heading bootstrap range for the per-code gain is −0.0990 to +0.1043.

The private law expects 184 active codes with a high applicant. It avoids the earlier shortage of high codes by predicting **704 high among 737** first filers conditional on counts. Treating statements as exact reports of type now fails in the opposite direction. The 95 observed filings reporting an alternative cap the full high count at 642 even with arbitrary hiding. Under independent markets the central model interval is 693–715. If instead the claim equaled successful proof the predicted count would be 493 with interval 468–518. The observed bounds 185–642 permit that interpretation on totals alone.

**Fresh responses, reverse transfer.** Train on List 2 alone to keep List 1 dispositions out of estimation. Both histories and calendar updates use strictly earlier names at prediction. List 2 supplies the clock and calibration. On the remaining 359 List 1 statements, calibrated private difficulty scores 0.68179 against 0.67805 for the common state and List 2 rate. Raw private AUC is 0.462. Multiplying high probability by 0.7 scores 0.68116. The apparent approval improvement therefore fails its separate statement test. This is a transfer to earlier applications whose answers were unseen, with selection inherited from the replication. Neither model identifies whether any particular statement was truthful.
