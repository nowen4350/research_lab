# Can one buyer explain a quarter of missed joint objections?

[Study](objection-supply.md) · [Entry tests](objection-game.md#are-multiple-sellers-responding-together) · [Probability bounds](objection-tails.json) · [Solver](objection_tail.py) · [Independent register check](objection_campaign_exercise.py)

**Yes.** In 2020 Q2 the reversal model expected 39.18 cases with all three names objecting, under independent sellers. It saw zero. If cases are independent the probability of zero is at most 1.55 × 10⁻³⁸, even allowing arbitrary seller dependence within a case. Allowing requests from the same buyer to move together raises that upper bound to **5.94%**. The next quarter reveals the converse problem. Almost the whole apparent failure in the two tails depends on what is assumed about common buyers and how sellers' filings are related.

These are **post-score diagnostics** of frozen probabilities, conditional on the observed menus. The periods, directions, seller examples and thresholds are explored after the fact. Treating the resulting numbers as prespecified significance levels would be misleading. The original four tests still fail on their own criteria.

## Condition on the submitted menu

Take the three held marginal probabilities on each request. A triple requires all three named sellers, regardless of any other objectors. If their probabilities sum to s, a triple has probability at least max(0, s − 2) and at most their minimum. The lower endpoint packs the three absence events as disjointly as possible. The upper nests entry events. Independent private costs and deterministic best responses given the observed state instead fix the triple probability to the product. The three calculations leave every marginal prediction unchanged.

A useful subset consists of all requests on which the lower endpoint is positive. Membership uses **only the frozen predictions**. A positive lower endpoint forces some probability of a triple while leaving the outcome uncertain. The [two-cohort audit](objection_campaign_exercise.py) reconstructs the ordered menu, compares the full response-array hashes with the original lock, then joins status and objection names from the portal. [The aggregate check](objection-menu.json) includes counts and forecast sums for this subset.

| Reversal model | Q2 2020 | Q3 2020 |
| --- | ---: | ---: |
| All steel requests | 26,008 | 29,352 |
| Triple count | 0 | 26 |
| Range of expected counts from marginals | 38.55–47.86 | 13.68–22.46 |
| Requests with positive lower bound | 46 | 19 |
| Distinct buyers on that subset | 1 | 1 |
| Triple cases on that subset | 0 | 19 |
| Expected Nucor, U.S. Steel, AK on that subset | 43.02, 44.55, 42.99 | 16.95, 17.95, 16.78 |
| Actual, same names | 20, 20, **0** | 19, 19, **19** |

In Q2 those 46 are California Steel's Japanese filings under 7207120050. Of them, 25 were withdrawn and one with an earlier open window was later denied without any indexed objection. The other 20 were already marked denied. Each of those 20 has exactly Nucor and U.S. Steel. For these 20 alone the original forecasts sum to 18.65, 19.34 and **18.63**. This is an outcome-selected check. It shows withdrawals alone do not account for the missing third name. It does not estimate entry probabilities conditional on denial.

Across all 46, the highest AK probability is .97590. With arbitrary dependence, the probability of **no** AK objections there cannot exceed .02410 for these frozen marginals. This follows from the single largest probability. Acquisition, changing targets, coverage or an unstable baseline could all explain miscalibration. The [company transaction record, p. 16](https://www.annualreports.com/HostedData/AnnualReportArchive/c/NYSE_CLF_2020.pdf#page=16) is a reason to check names. In Q3 the high-probability cases identify a different buyer, NLMK Pennsylvania, on one July day, all Russian origin. Seventeen share the Q2 code. Two are 7207120010. Each has all three names, as do the other seven requests in that episode. The [court's separate assessment](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00507/pdf/USCOURTS-cit-1_21-cv-00507-2.pdf#page=18) illustrates why multiple named objectors need not supply multiple usable alternatives.

Omit the buyer with highest sum s in each quarter. In Q2 that leaves 25,952 cases and in Q3 29,326. The minimum expected triple count and the realized number are then **both zero in each quarter**. No observation in either positive-bound subset lists China. This is a thin basis for generalizing to other campaigns.

## How much can dependence change?

For a block with arbitrary internal dependence the greatest probability of zero triples is one minus the largest request-level lower bound in the block. Nest the triple events to attain this. Multiply across independent blocks.

| Independence imposed between | Q2 upper probability of zero | Also assume independent sellers per request |
| --- | ---: | ---: |
| All requests | 1.55 × 10⁻³⁸ | 1.15 × 10⁻³⁹ |
| Buyer × product × day groups | .00353 | .00291 |
| Days | .00353 | .00294 |
| Buyers | .05940 | .05258 |
| No independence across requests | .05940 | .05828 |

There are only two days in the influential Q2 subset. The pivotal-only and frequency baselines also struggle. Without any independence restriction their upper probabilities of zero are .05839 and .05203. Frequency has two different implicated buyers, reducing its upper bound under independent buyers to .00271. For the reversal, allowing one, five or ten missed triples raises the unrestricted upper bound on a count that low to .08596, .14553 or .19156.

In Q3 consider the opposite event of **at least 26** triples, still allowing arbitrary dependence across all applications. Independent sellers within each row give an upper probability of **.01673**. Keeping all the same marginal forecasts and allowing within-row dependence raises it to **.78614**. For pivotal only the pair is .01820 and .80843. For frequency it is .00068 and .10923. A common product state can affect all three sellers. This is evidence about the joint assumptions, with no identification of coordination or deliberate strategic misreporting.

The older held quarter also had no triple. Under the first game its marginal-only upper probability is .03973, against .07326 for the rich control and .93071 for frequency. Removing one peak buyer raises the game's upper bound to .95544. Neither the alternative old current-capability target nor the portal's first held quarter forces a positive triple probability on any request.

## Sharp count bound

Let t₁ ≥ … ≥ tₙ be the probabilities of the events being counted. With arbitrary dependence, for 1 ≤ k ≤ n the greatest attainable probability of at least k events is

    min(1, min over j = 0,…,k−1 of (t_{j+1} + … + t_n)/(k−j)).

For the upper bound remove the j most likely events. A success still needs k−j of the others. Apply the expectation bound to their count. To see sharpness take a minimizing j and let r be the result. When 0 < r < 1, the first j probabilities are at least r and all remaining probabilities are at most r, by comparing adjacent choices. Give probability r to a state in which all first j occur and exactly k−j of the rest occur with conditional probabilities tᵢ/r. These lie in the unit cube and sum to k−j. Every vertex of that slice is binary because any fractional vertex would have two fractional coordinates that could move in opposite directions. Thus a mixture of subsets exists. In the remaining state use only the first j with probabilities (tᵢ−r)/(1−r). Zero and one follow directly, using the cube with coordinate sum at least k in the latter case.

Apply the bound to triple probabilities at their upper endpoints for the right tail, and to non-triples at their upper endpoints for the left. Any coupling of those indicators can be completed by drawing the seller vector conditional on each indicator from an attaining one-row law. For the product restriction use the conditional independent-seller law within each branch of that construction. The resulting marginal law per row is the product, even though the completed rows can be dependent. The [scientific exercise](objection_exercise.py) checks both tails against direct linear programs on all binary seller patterns for one, two and three requests.
