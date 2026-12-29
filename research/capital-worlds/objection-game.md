# Does a disputed order book predict who objects?

[Study](objection-supply.md) · [Conduct diagnostics](objection-conduct.json) · [Operating evidence](objection-external.json) · [Commit sequence](objection-replay.md#four-prediction-locks)

**All four joint tests failed.** The sign of the proposed capacity effect looks promising in one quarter and reverses elsewhere. There is also a substantial change in the disposition of large pipe cases around a mill idling. A prediction based on that change fails in the next year.

All forecasts are retrospective and conditional on the request menu. A posted request reveals reported need, quantity and possible origins. The supplier sees more about its own costs and capabilities. The archive records indexed opposition and, separately, a disposition. It has no sample of nonfiling buyers whose supply problem would have justified a request. The extensive margin here is a **seller filing** conditional on the buyer having filed. The later models forecast Commerce's disposition marginalizing over opposition. No 2021 objection marks were used. These are US records. China in the tables means origin on a US application.

## A separable response to the buyer

See [design](objection-protocol.md), [probability lock](objection-predictions.json), [scores](objection-scores.json) and [equilibrium code](objection_game.py). A seller pays a private logistic filing cost and values preventing an exclusion. Other objections can make it redundant. Let p be the three probabilities for Nucor, U.S. Steel and AK Steel. Write the incremental utility in logit units as

    logit p_i = X_i β + 2 [∏_{j≠i} (1 − p_j/2) − 1] − log(1 + 0.09 (Q_i+q)/1,000,000).

An active rival independently preempts half the benefit. Each seller treats the others' propensities as given. A full pivotal benefit is absorbed into the intercept. An objection can attract real orders, trigger scrutiny or use scarce staff. The last term prices a hypothetical 9% call on earlier opposed tonnes Q plus incoming tonnes q. Q loses weight linearly over a year and counts an earlier request at most once per name. No co-objector on the same request enters the predictors. The [GAO utilization figure](https://www.gao.gov/assets/gao-23-105148.pdf#page=14) motivating this stress is about **approved exclusions**. We have no objection-to-order conversion rate.

This continuation can feed another game. For a proposed request integrate over the three simultaneous yes/no choices. Another stage may translate their joint distribution into expected denial or exposure. The conditional Bernoulli product is an additional independence assumption. One can replace that kernel without changing a marginal log score. At fixed covariates the simultaneous probability map contracts with maximum row sum at most 0.5. Implicit differentiation accounts for the rivals' responses in fitting. The first two designs refit each specification separately. Tests check gradients by differencing and the fitted solutions have sub-10⁻¹¹ probability residuals. The statistical fit need not be a global optimum.

The identification problem is exact. For any interior probability vector choose the baseline separately in each state as log odds less the modeled benefit plus the modeled cost. That makes either load sign, or zero preemption, rationalize those probabilities. The forecast comparisons restrict the baseline, history and pricing rules. A failure has content for those restrictions. It cannot establish zero strategic interaction.

### First transfer

Old training spans July–October 2018 by posting and the held quarter is January–March 2019. The portal uses August–October 2019 by receipt and January–March 2020. Use 45-day lagged histories frozen before transfer. Portal histories also require the latest feasible interpretation of each unpadded mark date to precede the information cutoff. There were 901 ambiguous development marks and 21 first-quarter marks with even the earliest lag over 60 days. The old processing snapshot lacks objection dates entirely. See the protocols for prior views of aggregate totals, examples, court episodes and the indexed future menus.

Loss below is mean negative binary log probability in nats per request-name pair. Smaller is better. Fit columns are in-sample. `Current` is the separate old target of at least one affirmative current-capability answer. A rich statistical control includes multilevel product, buyer, buyer-product, own and rival response history, scale, origin and reported shortage. The adaptive model fits load effects freely. Maximum collapses the earlier age-weighted book by buyer and code.

| Specification | Old fit | Old held | Current held | Portal fit | Portal held |
| --- | ---: | ---: | ---: | ---: | ---: |
| Named rate | .24137 | .09833 | .07771 | .09762 | .08220 |
| Scale and product | .15049 | .10390 | .08643 | .02961 | .06165 |
| Hierarchical product frequency | .25960 | .03505 | .03992 | .08756 | **.04866** |
| Rich | .11057 | .03274 | .03996 | .02108 | .10866 |
| Adaptive | .10864 | .09455 | .07848 | .02095 | .12019 |
| Pivotal only | .11136 | .03233 | **.03948** | .02144 | .11449 |
| Cost only | .11068 | .04468 | .04207 | .02106 | .10958 |
| Both, primary | .11137 | .04326 | .04113 | .02142 | .11537 |
| Maximum | .11127 | .03466 | .03968 | .02143 | .11445 |
| Opposite cost | .11201 | **.02819** | .03999 | .02145 | .11378 |

Old training contains 4,244 positives in 61,911 pairs, portal 1,133 in 56,022. The old held quarter has **92 of 8,604**, current 81, portal **1,090 of 65,124**. The primary model predicts 2.98% against 1.07% realized in old and 0.74% against 1.67% in portal. The old area under the ROC curve is .976 despite this calibration error. On the portal, 711 Nucor events on 21,708 requests face a mean prediction of 0.26%. A narrow history can underpredict a new campaign badly. An unknown effective clock and [changes of ownership, PDF p. 16](https://www.annualreports.com/HostedData/AnnualReportArchive/c/NYSE_CLF_2020.pdf#page=16) also weaken name persistence.

Gain equals control loss less proposed loss. Against rich the primary gains are **−.01052** and **−.00670** versus the required +.001 each. Central 95% ranges of 4,000 buyer-block resamples are [−.01765, −.00581] and [−.01688, +.00076]. Heading-block ranges are [−.03315, −.00523] and [−.03033, +.00125]. All one-buyer, one-heading and one-seller deletions retain a loss. In a different estimand weighting portal headings equally gives +.00122. On any-China requests the original gains are −.00049 (4 positives in 1,302 pairs) and −.00449 (191 in 12,879). No rescue by deleting new products. Giving each method the actual held seller totals through logit intercept shifts after scoring changes old gain to +.00032 and portal to −.00489. That is an infeasible calibration diagnostic.

### Can the opposite sign travel?

[Second protocol](objection-reversal-protocol.md) · [Lock](objection-reversal-predictions.json) · [Scores](objection-reversal-scores.json)

The old reversal suggests that high exposure might signal continuing activity or a low cost of reusing materials. After seeing the two first quarters, anchor to the strong empirical frequencies at four, six and ten digits. Use a smaller penalized adjustment. Fit October 2019–January 2020 on 74,391 pairs with 1,122 positives. Histories require 60 days and an earlier latest feasible response date. Forecast both subsequent quarters from April 1 with no updating between them.

| Held quarter of 2020 | Events / pairs | Frequency | Recent frequency | Calibrated | Pivotal | Positive cost | Reverse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q2 | 609 / 78,024 | .02791 | .02616 | .02408 | .02298 | **.02283** | .02318 |
| Q3 | 554 / 88,056 | **.01632** | .05125 | .01866 | .01894 | .01885 | .01922 |

The reversal loses .000204 and .000277 against pivotal only. Every one-seller, one-heading and one-buyer deletion keeps that sign. Buyer resampling ranges cross zero, [−.000554, +.000047] and [−.000937, +.000265]. Correcting held seller counts still loses .000206 and .000275. Giving each buyer, product, origin vector, quantity and day signature equal weight also retains the negative signs. The ordinary charge improves on pivotal only by less than .00015 in either period. It loses to unmodified frequency in Q3. For any China, positive cost beats reverse in Q2 by .00126 and loses in Q3 by .00016. Full results include frozen age, other-heading load, freely signed load and probability floors. None changes the prespecified result.

## Are multiple sellers responding together?

This [exploratory check](objection_dependence.py) asks how much is determined by marginals. With three entry probabilities, sum s, maximum h and minimum l, the sharp probability range for at least two entries is

    max(0, (s−1)/2, s−l−1)  through  min(1, s/2, s−h).

For three entries the range is max(0, s−2) through l. Bounds follow by counting total events and considering each pair. The endpoints are attainable by distributing mass over the eight outcomes. The numerical exercise checks both against eight-state linear programs. Adding across requests gives bounds on an **expected count**, never a deterministic interval for the realized count.

The Q2 reversal predicts 39.18 triple objections under independence with possible means 38.55–47.86 under arbitrary dependence. There were zero. Recalibrating marginals to held totals drops the predicted mean to 0.88. In Q3 there are 26 triples against 14.57 and even the recalibrated range ends at 22.41. The [sharp probability bounds](objection-dependence.md) attribute almost all of both discrepancies to one buyer in each quarter. A flexible latent common state could induce clustered filings, especially among repeated specifications. This does not establish collusion or a filing response to another seller.

Shuffle each name's marks independently within buyer, ten-digit product, ordered origin vector and receipt day. Q2 has 45 cases with at least two of the three names versus 36.77 under exchangeability. The Monte Carlo upper tail with a plus-one correction is 1/4,001. Only **four cells and 58 rows** permit two seller margins to vary. Exclude unresolved cases and those still marked objection window open at the earlier snapshot and it becomes 45 versus 44.33, upper tail .333, with only six informative rows. Omitting California Steel also erases the strong result. Q3 has **zero** informative cells, mechanically giving 34. Conditioning can remove nearly all support. Resolution is itself selected.

For resolved Q2 requests let the binary treatment be any indexed objection. Allow both potential dispositions to vary without shape assumptions, identifying the factual one by consistency. The average effect on denial lies between −.043 and +.957. The corresponding Q3 interval is −.051 to +.949. A predictive association leaves even the causal sign open.

## A mill going idle

[Operating check](objection_tubes.py) · [Decision protocol](objection-route-protocol.md) · [Lock](objection-route-predictions.json) · [Scores](objection-route-scores.json)

[U.S. Steel 2019, PDF p. 36](https://www.ussteel.com/documents/40705/43725/2019%2BAnnual%2BReport%2Bon%2BForm%2B10-K.pdf/19a3251b-9ba8-02a5-3f82-389a090edf60?download=true&t=1768301289732&version=1.0#page=36) gives Lorain 380,000 net tons/year and a 10.125–26 inch size range. Fairfield's maximum is 9.875 inches. The [2020 report p. 34](https://www.annualreports.com/HostedData/AnnualReportArchive/u/NYSE_X_2020.pdf#page=34) and [2021 report p. 24](https://www.annualreports.com/HostedData/AnnualReportArchive/u/NYSE_X_2021.pdf#page=24) describe the April 2020 indefinite idling. A size split using the Census concordance has unusually good historical support. Among 2018 U.S. Steel objections in the selected large seamless classes, 338 of 338 list Lorain alone on current routes. For 41 of 41 small ones the recorded plant is Fairfield. Intermediate codes straddle the boundary. A large code need not fit even Lorain.

In the portal **every** opposed large case received in 2020 has U.S. Steel as the sole distinct named objector. The later denial fractions by quarter are 252/254, 166/312, 13/217 and 105/267. Even after April, 634 such requests arrived and 149 were denied. If time is measured by earliest possible opposition date after April, the count rises to 803 and 291 denials. These later records identify a name, with no confirmed site, current ability or fraction. Inventory, different claims, other denial grounds and possible restarts all matter.

Matching Q1 to Q3 on buyer and code gives at most 141 pairs in two buyers. Over **every** maximum matching the denial change is between −95 and −93 percentage points. Retaining exact origins leaves two pairs. Adding exact kg leaves none. In the Q3–Q4 rebound 41 pairs survive all fields and even the least favorable matching gives +24 points. This reversal during continued reported idling argues against a sole mechanical explanation. Match intervals concern support, not independent trials.

### Would the historical route cover the orders?

Give Lorain its full specified gross 344,730 t/year across each 365-day request window starting at receipt. This is deliberately favorable even during the shutdown. Nine extreme quantities in one buyer-code-day batch total 3.364 million tonnes. The country parts sum to 7,581 t. The [annual customs check](objection_customs.py) finds only 2,666 t nationwide in that code in 2020 and 2021 together, of which 55 t from the indicated countries. Do not silently rescale the records.

Removing those nine leaves 1,041 requests totaling 1,263,190 t. Every one fits in isolation even though the common fraction stops at **50.57%**, with 628,176 t available to a 1,242,126 t cut. Hypothetical reopening in July 2020 or January 2021 lowers this to 45.95% or 30.99%. Continued idling after April makes some hypothetical new-production windows empty. With the mill always working, taking only internally balanced requests (parts agree within one kg) raises coverage to 110.37% and collapsing identical day signatures among the sub-10,000 t cases to 217.33%. Under 10,000 t, any-China cases reach 55.52%, others 546%. Requiring production denials gives 99.00% under 10,000 t or 316.84% among internally balanced tickets. This is a route stress. The arithmetic cannot transform missing portal fields into supply promises.

## Can the decision pattern transfer?

After seeing those reversals, freeze the pre-October 2020 joint history of denial and sole U.S. Steel opposition in the earlier `01/19` snapshot. Use buyer and product smoothing. Hold the probability of sole opposition fixed. For large codes alone replace the conditional denial probability in that branch with 0.1. Forecast denial before observing any opposition in February–June 2021. The archived vintage names are imperfect clocks. The [provider](https://www.quantgov.org/tariffs) has inconsistent year references. The later `11/09` status is the scoring label. Actual resolution dates remain unknown.

Out of 2,316 indexed requests across the defined sizes, 1,620 are large. Of 1,613 resolved large cases **354 were denied**, 21.95% versus 3.11% predicted. The proposed loss .6694 beats a Q3-only hierarchy at 1.1235 but loses to the full hierarchy at .4146. Gain −.2548 has a buyer resampling range [−.5410, −.0262] and assigning all seven unresolved either way gives [−.2607, −.2530]. Even outside the two discovery codes, .5937 loses to .4054. Within China-listed cases .1 gives 1.101 against .607, elsewhere .287 versus .244. The all-denial stress for that branch gets .4007, an opposite extreme chosen with hindsight.

Denials go from 133/191 in February to 1/259 in June. Across February–April versus May–June only 95 matched pairs remain at exact buyer, product, origin and kg. The maximum-matching change ranges from −16.8 to −6.3 points. A composition change alone under these controls is incomplete. They cannot control grade, review time, the identity of an examiner or exact terms.

## A final test of the history signal

[Renewal protocol](objection-renewal-protocol.md) · [Lock](objection-renewal-predictions.json) · [Scores](objection-renewal-scores.json)

After opening the decision test, only one of 610 resolved large cases citing a digit-only earlier grant to the same buyer and code through December 2020 was denied. This discovery used the later snapshot of prior outcomes. For an honest second test go back to the earlier snapshot, pre-October history and fixed definitions. On exact citations of previous grants divide predicted denial odds by four. Compare to a detailed hierarchy including exact origins and a size bin. Score all July–August 2021 steel requests in two required panels.

| Panel | Resolved / menu | Denied among strict matches | Other citations | No citation | Detailed loss | Adjusted loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7304 | 2,607 / 2,929 | 45/512 | 9/643 | 200/1,452 | .29786 | .31473 |
| Other steel | 10,122 / 11,801 | 75/2,288 | 956/3,637 | 1,288/4,197 | .37000 | .36676 |

The 7304 gain is −.01687. Its buyer resampling range is [−.05012, +.00048]. Even all adverse or favorable completions of unresolved statuses yield a loss between .01484 and .01626 over the full menu. Elsewhere the gain +.00324 has a buyer range [−.00452, +.00945], with possible full-menu gains [−.00457, +.00407]. Within that panel July loses .00040 and August gains .01167. China-listed cases lose in both panels. Neither blanket adjustment nor learned citation effects beat the detailed baseline in both. A previous decision, an applicant's explicit citation and the underlying product are different signals.

These ranges describe sampling sensitivity or exact missing-outcome possibilities as specified, with no general coverage guarantee for campaigns clustered across buyers, months or sectors. Licensing, renewal and objection incentives could be tested much more sharply with linked examination dates, verified purchase orders and the supplier's delivery record for *all* matched opportunities, including declined orders.
