# What changes the value of silence?

[Results and replay](filing-signals.md) · [Entry protocol](filing-protocol.md) · [Game and likelihood](filing_game.py) · [Alternative explanations](filing_identification.py) · [Checks](filing-challenges.json)

The unit of the game is one potential first request by an organization on a ten-digit US import code. A common state and the possibility of shared relief connect decisions within that code. Each product supplies a distribution of postings, grant marks and expected relief. A higher-level model could combine those distributions under an explicit joint law. The indexes do not supply a national cost of granting exclusions, a concession game or the dependence across markets required to price that policy.

## Entry and screening

The public state is a vector X of [economic covariates](filing-sources.md#market-controls-and-prior-work). The analyst uses p as the probability of high substitution difficulty. The potential applicants know the state z and market activity m, have a common gain from relief h equal to 0.1 or 1 and independent private documentation costs uniform on [0, 0.5]. The model gives filing opportunities Poisson mean M = m exp(Xθ). Activity m has support 0.2, 0.6 and 2.6 with probabilities ¼, ½ and ¼. It has mean one and is independent of difficulty given X.

An interested person choosing to file pays the cost. We model an effort that reaches posting. Earlier unsuccessful formatting attempts are unobserved. After filing, a high type substantiates the hardship with probability 0.7. A low type cannot produce this proof. Either can submit a dossier. An agency observing the proof grants if Xβ plus 2.25 times an indicator of proof exceeds a private logistic threshold, independent across first requests conditional on the state. This imposes a benefit from proof and allows other grounds for granting or denying. With σ the logistic function, grant chances given posting are

    a₀ = σ(Xβ)
    a₁ = 0.3 σ(Xβ) + 0.7 σ(Xβ + 2.25).

A form saying no alternative exists is a potentially strategic statement. No record reveals whether officials verified it. The [earlier buyer game](tariff-game-design.md#exact-response-game) motivates the prior, high-only verification and effort costs. The US analogue adds many potential applicants and a separate agency screen, and replaces the Beijing timing incentive with potential relief. No Chinese coefficients or decisions are fitted here.

Suppose one other grant covers the applicant independently with probability ρ. This represents overlap of the requested products. It is distinct from USTR's rule that a covered product qualifies across importers. A focal opportunity faces a Poisson pool of other opportunities with the same mean. Under independent private-cost thresholds, other first filings are Poisson with mean λ. The probability of no compatible award from them is exp(−ρλa). A new filing helps only on that event and if it wins. Thus the incremental expected gain before cost is h a exp(−ρλa). The optimal cutoff yields

    λ = M min{1, 2 h a exp(−ρ λ a)}.

The right side is continuous and nonincreasing, and the left strictly increasing from zero through M. The intersection is unique. At ρ = 0 take λ = M min(1,2ha). Otherwise take the smaller of M and W(2ρMha²)/(ρa), where W is the nonnegative Lambert function. The model uses ρ = ¼. Independent scalar roots and finite differences check computation. No experiment established these utility scales.

## Likelihood and information

For k first names with g grants, sum over six states using weights w. Conditional on a state the likelihood of the count and the observed ordered marks is

    exp(−λ) λᵏ / k! · aᵍ (1−a)^(k−g).

This treats the initial post per name–code pair as a single choice. Later paperwork is outside this likelihood. Menu probabilities of any filing and of any successful first posting are 1 − Σ w exp(−λ) and 1 − Σ w exp(−λa). A randomly selected first arrival has grant probability Σ wλa / Σ wλ. Selecting a random active code instead would weight states by 1 − exp(−λ).

The analyst learns from strictly earlier postings. Assume their times are independent of state and disposition conditional on participation. Let τ be the fraction of first postings on the development list strictly before the same day relative to its deadline. At an arrival following r different earlier names at that code the weights become proportional to

    w λ^(r+1) exp(−τ λ).

An arrival contributes one power of λ, the earlier names supply r more and absence of additional arrivals supplies the exponential factor. Same-day postings have no precedence over one another for this purpose. A repeat gets its first game prediction. [Conditional scoring](filing_predict.py) checks that reading outcomes leaves predictions unchanged. Given the complete count and number granted, every configuration of the first marks within a code has the same probability under the joint law. Multiplying marginal arriving scores would generally give the wrong joint distribution.

The game is simultaneous. These updates change what an analyst can predict. They do not establish that a company could see any particular request before filing. On List 2 just 286 first posts were visible by closing, 158 of them after a rival. The largest difference between the two deadline-aligned empirical posting distributions is 15.6 percentage points. Censoring history at closing gives approval loss 0.6399. Substituting the final List 2 posting clock gives 0.6324 and using all eventual names gives 0.6267. Those two are hindsight checks. Spreading arrivals uniformly across the official window gives 0.61593, nearly level with 0.61596 for the full history control. The 0.61076 training-rate forecast still wins. This sensitivity weakens a story about the value of observing the queue.

## A potential beneficiary

For a hypothetical focal posting with r earlier names and fraction τ elapsed, compute

    B = (1−ρ a)^r exp(−ρ a λ (1−τ)).

Conditional on state, B is the chance of missing all relief from others if the focal party stays silent. Its expected gain under silence is h(1−B). Its gross incremental gain from filing is h a B. Average these quantities using the arrival posterior on the 286 pre-close cases. Consider one extra earlier name. First hold the inferred state distribution fixed, then also let the additional observation change it.

| Scenario | High probability | Chance of covering relief in silence | Value of silence | Gross gain from filing |
|:--|--:|--:|--:|--:|
| Observed histories | 0.553 | 0.584 | 0.423 | 0.079 |
| One extra name, fixed beliefs | 0.553 | 0.617 | 0.443 | 0.069 |
| One extra name, revised beliefs | 0.678 | 0.706 | 0.553 | 0.074 |

An extra filer can both reduce the incentive to contribute and suggest a larger stake. Units are assumed utility, with high relief normalized to one. In this calculation other names may produce compatible awards even though the code contains different specifications. At zero overlap the first effect disappears. These are conditional calculations under the original selection rule. Sequential re-entry would require a new game.

## Same records, opposite inferences

For any assumed overlap ρ′ define the number of potential applicants through its state-specific Poisson mean

    M′ = λ / min{1, 2 h a exp(−ρ′ λ a)}.

Substitute M′ into the entry equation. Every state has exactly the same λ and a as before. The entire distribution of coded postings, posting histories and first decisions is identical. This construction relaxes the fitted restriction that opportunity mass is independent of difficulty conditional on X and m. It gives a concrete reason that assumption matters.

Keep each such pool fixed and switch to relief specific to the applicant. All schedules initially give 198.56 expected active codes and 1,326 expected name–code filings, far above the observed 737 filings. Predicted changes in total filings are especially sensitive to the inferred pool.

| Assumed starting overlap | Expected opportunities summed across codes | Active codes after removing overlap | Name–code filings after removing overlap |
|:--|--:|--:|--:|
| 0 | 13,684 | 198.56 | 1,326 |
| ⅛ | 19,319 | 200.07 | 3,003 |
| ¼ | 34,308 | 201.49 | 11,116 |
| ½ | 522,362 | 203.91 | 456,131 |

At complete overlap this inversion requires more than four billion expected opportunities. That is a warning about extrapolation. Even the fitted model predicts about 49 codes with at least ten names versus 17 observed. The exercise identifies an ambiguity in the data. It cannot estimate how many additional firms would file under a new rule.

There is a further ambiguity. Let the agency reward documentation of a latent administrative priority Z. Allow actual hardship H to have exactly the same prior p as Z. Couple them with joint high probability p, p² or max(0,2p−1), respectively. As before, use M′ in each state, now with gain determined by H and agency response by Z. Conditional on Z the posting and grant process is unchanged for either H. For a code with no filing, update by exp(−λ). Average over the 226 actually silent List 2 codes.

| Link to actual hardship | Mean prior | Mean after silence |
|:--|--:|--:|
| Fully aligned | 34.65% | 17.78% |
| Independent | 34.65% | 34.65% |
| Maximally opposed given those priors | 34.65% | 43.21% |

The sign flips on all 413 codes evaluated under hypothetical silence. The alternatives reinterpret what the agency values and allow a different unobserved pool. They relax the maintained behavioral assumptions. Even an observed self-report could have the same conditional distribution under all three if its relationship to verified hardship is left free. An independent measure of substitution options for eligible firms **including nonfilers** would restrict that freedom.

## Estimation

The [input constructor](filing_inputs.py) uses log one plus China value, outside value, China card count, positive entry districts and suffix count. It includes the Herfindahl index of China value by district, indicators for zero China or outside trade and a changed schedule definition. The full design adds China share, log one plus positive outside origins, outside-origin concentration, the prior, quantity change and missingness. Use 0.5 for undefined share. The prior is 0.1 plus 0.7 times the average of share, 10/(10 + outside origins) and (1 + 2016 outside quantity)/(2 + both years' outside quantities). Use neutral quantity change if both values vanish or description and primary unit cannot be matched across 2016, 2017 and the April schedule. This affects 528 development and 78 held codes. Quantities are comparable only within a code.

The [design](filing_predict.py) standardizes continuous covariates on the training menu, clips at five standard deviations and adds unscaled two- and four-digit indicators. A held-only sector has no learned coefficient. The quadratic control adds standardized products of the scalar covariates. Timing controls use days relative to the deadline, signed log distance, a late indicator and squared days. History adds log one plus earlier distinct rival names and other codes for the same name. The document control also includes prior same-name same-code documents. Learn history scales on the corresponding training arrivals.

Minimize mean negative log likelihood plus 0.005 times half the squared slopes. Binary fits average by the target unit. Joint fits average by eligible code. Use L-BFGS-B with analytic derivatives. Check one-sided derivatives at the participation cap by finding a small convex combination of the gradients there. The selected base fit has a residual below 0.000002 for that stationarity check. Across game variants the maximum entry probability error is below 5 × 10⁻¹⁶. Different starts reach different solutions, most notably without overlap. Report every start in the [score ledger](filing-forecast.json). The lowest penalized development objective wins. This supplies no global optimality certificate.

The competing statistical mixture uses the same activity distribution and a separate equiprobable binary state. It adds fitted shifts to log filing intensity and the grant logit. Orient labels by making the first shift nonnegative. It estimates shifts 0.324 and 1.118, allowing positive sorting without explicit screening or free riding. A pooled behavioral control sets both gains to 0.5 and the proof premium to zero. The adverse specification reverses the premium. Additional [count and link tests](filing_competition.py) use a Gamma–Poisson likelihood for names and complementary log-log binary controls, with and without the activity mixture. Under independence across codes one can convolve the count distributions. Common applicants and policies make the resulting tail areas diagnostics of the maintained model only.

In the exploratory [April activity refit](filing_vintages.py), the version with no proof effect needed an additional numerical check. Two starts had gradients near 6.1 × 10⁻⁵ and a single high-type state within 10⁻⁶ of its log participation cap. Constrain log(2a) − ρaM to zero at that state and refine by sequential quadratic programming with the same analytic likelihood gradient. Require the equality within 10⁻¹⁰, no objective increase beyond 10⁻⁹ and the original unrestricted stationarity check at 2 × 10⁻⁵. The polished residuals are below 4 × 10⁻⁸. Different solutions across starts and rules remain possible. The [challenge ledger](filing-challenges.json) retains the initial diagnostics.

## Ordering and calibration

These checks were devised after scoring. They separate three questions about binary log loss.

1. **Does the game rank the right cases high?** For the same set of held cases let L(A,B) place model B's sorted probabilities in model A's order. Average the log loss over ties, with all orders inside a tie equally likely. Let G denote the game and C a control. Attribute half the sum of L(C,C) − L(G,C) and L(C,G) − L(G,G) to order. The rest of the gain L(C,C) − L(G,G) is due to the distribution of probabilities. This averages both possible orders of replacing the two ingredients. Recompute the swaps after each heading deletion. No outcome enters the rearrangement. It uses the complete held prediction set, including future arrivals in the approval diagnostic. It cannot serve as an online rule.
2. **Can a statistical model learn the correction on the development list?** Leave out each of 134 four-digit headings in turn. For the full and activity logits, relearn the features, scaling, sector coefficients and probabilities using the remaining List 1 codes. For each target fit an unpenalized intercept and slope on the out-of-heading log odds. Give each code one vote for posting and each first filer one vote for approval. Apply the correction to the original List 2 log odds. A distribution contribution in the first calculation need not correspond to correctable miscalibration.
3. **What if both games can also recalibrate?** Use five common folds on the original economics. Sort the development heading strings by SHA-256 of `filing-calibration-v1/` followed by the four digits, and assign round-robin starting from zero. Refit the activity control, full logit and both games on the other folds. Learn the arrival clock on their first filings alone. When scoring an omitted code use its strictly earlier arrivals and the posting day, with no grant labels. Estimate the same two scalar corrections per model by target. This separate calibration need not define a coherent joint game. It leaves joint likelihoods and the counterfactual calculations untouched.

The [implementation](filing_order.py) keeps the observation and estimation rules separate. A positive slope preserves strict order in exact arithmetic. In the private approval comparison, 98 of 113,740 positive–negative pairs changed ranking contributions after recalibration. The maximum gap among those pairs was 1.12 × 10⁻¹⁶ or less. The AUC moved by −0.0000703. A pairwise check reconstructs the change and rejects differences at or above 10⁻¹². The other seven comparisons preserved all pairwise contributions. Applicants can operate in multiple headings. None of these heading splits guarantees separation by company.
