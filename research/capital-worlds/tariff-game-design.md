# Implementing the tariff bargaining test

Supplement to the [committed protocol](tariff-game-protocol.md), fixed before the new scores. The 2019 decision, earlier [aggregate results](tariff-test.md) and some examples were already known. No tuning or later flows. A chapter holdout tests transfer within one retrospective decision.

## Inputs and fixed scales

Reuse the [frozen ranking](target-prediction.json) including its exact sample and billionth-unit trade scores. [BACI HS17 V202601](target-inputs.json) supplies 2017–18 bilateral value in thousands of USD and quantity in tonnes. Let S be the mean of the US shares of Chinese imports by value and weight in 2017. Let T be the analogous Chinese share of US exports. Use the old value fallback for missing weights. Let n count other positive suppliers to China, B be US sales to China in thousands of dollars and Qᵧ be tonnes from all other suppliers to China in year y. Choose

- V = (√T + min(1, log(1+B)/log(100001))) / 2.
- p = 0.1 + 0.7 × (S + 10/(10+n) + (1+Q₁₇)/(2+Q₁₇+Q₁₈)) / 3.

V gives equal weight to dependence and size, saturating size at $100 million. p gives equal weight to dependence, supplier scarcity (midpoint ten) and relative outside contraction. One tonne regularizes each year. With any missing outside weight in either year set the contraction term to 0.5 and the log change to zero. Absence of a recorded flow means zero. These are chosen scales, not estimates of a firm's outside option. 2018 changes can reflect earlier tariffs. Data revisions come from after the decision.

## Fits and scores

All new fits have two intercepts relative to omission. Compare a constant, six raw counts of earlier Chinese annex sublines, then counts plus the [old](tariff-protocol.md) 11 2017 trade and coverage features and three whole-county electoral measures. Add changes in log(1+B), log(1+n), top outside value share, both directions of value dependence and log(1+Q), missing outside weight and absent bilateral indicators, V and p. Call the result X. Shares with no market are zero, top share with no outside supplier one.

Compare independent logits on X with a shared preference version. **The primary control uses X and the identical two-state family likelihood as the game, with both strategic offsets set to zero.** Also fit this family control with indicators of the US schedule (removed from May, early only, late only, shared, against nonproposal) and a quadratic version with that schedule. The latter adds all pairwise products including squares of standardized, clipped features, standardizing and clipping the additions too. Drop constant training features. Use population standard deviations. The main game reserves pressure for the strategic offset, so X stays fixed when Washington moves. For a direct check using the same schedule indicators on both sides also fit a game with schedule indicators for prediction only.

In each four-fold training sample (and one full refit), maximize the sum of family log likelihoods divided by the number of products less the [specified penalties](tariff-game-protocol.md#same-decision-harder-comparisons). Integrate the product of probabilities **within** each family over equally likely priorities −1.4 and +1.4. Start at zero, use the analytic gradient and check stationarity. At prediction reset weights to ½ even in the in-sample comparison. The industry check removes from training every six-digit NAICS seen in the test fold. Keep all test rows.

Use mean negative log probability of the actual class and mean sum of squared errors in all three probabilities. For the earlier [paired rankings](tariff-test.md#the-frozen-test) use probabilities of any announcement, September, and September conditional on announcement respectively. Round ranking scores to billionths, award ties half, pool pairs inside each chapter, then average informative chapters. Also pool the 416 detailed exchanges, matching four-digit heading and all six counts. Evaluate held-chapter deletions without refitting and resample whole chapters with replacement (5,000 draws, seed 301, product-weighted mean loss advantage, sorted draws 125 and 4,875 counting from one). Treat this as sensitivity to chapter composition.

## Exact response game

At each local US pressure u and known family priority z, Washington and Beijing know X, V and p. The buyer alone learns h ∈ {0.1,1}, high with probability p, and a private attempt cost uniform on [0,0.5]. A high buyer may seek verification. Success probability s = 0.7, independent. Low cannot verify. Beijing sees only success or silence, then its own independent logit taste shocks. Washington learns its own independent concession cost c ∼ U[0,H] only after Beijing chooses. Types, costs and shocks are independent across products given the public variables and z. There is no aggregate resource constraint.

For September and December let L = (1,0.7), A = (0.4,0.7). Omission has zero burden. Washington concedes if c < d = uAV. Thus q = min(1,d/H), expected remaining load f = L − uAq and expected US loss conditional on the date is VL − dq + Hq²/2. With posterior high probability r, Beijing adds

    z + (V − 2.5(0.1+0.9r)) f + R u q

to its two fitted indices. Omission has index zero. Use H = 1, R = 2.5. Refit at the prior separately for H = 0.5, H = 2 and R = 0. Apply each reporting rule without updating those coefficients.

Let F(r) be mean load under the three-way logit. A high buyer saves F(r) − F(1) on success. For certificate probability t conditional on high, solve

    r = p(1−t)/(1−pt)
    t = s clip(s(F(r)−F(1))/0.5, 0, 1).

Use bisection on [0,s] for each state, check the residual and mix posteriors with success probability pt. The mapping is a contraction. The magnitude of F′ is 2.25 times the load variance, at most 2.25/4. The magnitude of dr/dt is at most 1/(4(1−s)). Their product times s²/0.5 is less than 0.46. No channel sets t = 0. Full information reveals the type for free. The dated channel allows the generous [first filing cohort](tariff-test.md#could-importers-have-warned-beijing-in-time) only, broad access allows everyone.

## Washington's comparison

Use held-sector responses for the May proposal groups revised to late only. Washington knows z. Report both states, their equal-weight average of indicators and, as a sensitivity, one decision before learning z. Compare to the rival replacing only R u q with the two constants R uₒ q(uₒ) at observed uₒ. Require identical probabilities and costs there. Change pressure and solve the reporting game afresh in both models. This is a local intervention. We place no probability model on the selection of observed US pressure by family priority.

For expected US cost C after responses, delay maximizes u b − C(u) over 0, ½ and 1 for all b between 2(C(½)−C(0)) and 2(C(1)−C(½)), inclusive. An inverted interval is empty. If zero is unavailable only the upper bound remains. For independent absolute cost perturbations ε per action, the slack C(0)+C(1)−2C(½) can move by 4ε. Check ε = 0.001, 0.005 and 0.01. Also check whether a common b works for both states and whether different optimal moves arise at one common illustrative benefit. These units have no dollar calibration.

For an institutional challenge, the [US notice, p. 2](https://ustr.gov/sites/default/files/enforcement/301Investigations/Notice_of_Modification_(List_4A_and_List_4B).pdf#page=2) distinguishes tariff subheadings at 75% Chinese share of US imports. Cross-check near and away from this threshold using reverse-direction 2017 and 2018 BACI shares among unambiguous May proposals. Treat these as proxies with a different product resolution. Check support restricted to delayed products above the threshold. A binding administrative timing rule would remove the choice entirely.
