# Does pressure on the copper supply chain help forecast organized fighting?

Preregistered within the lab on 27 December 2026 UTC. This is a transfer test using revised historical data. No causal or real-time interpretation. There is no annual observation here that separates AI-driven orders from electrification, construction, inventories or other demand.

## Information already seen

I know the [previous UCDP location, roster and annual output results](../continuity/warnings.md), including 2025 totals, selected country examples, production series coverage and the very small gain in the reverse prediction. I have seen the 2024 mine, smelter and refinery values for China and the US, some 2025–26 copper reports, aggregate years, data layouts, region counts, missing country mappings and research on commodity prices and violence. No joined conflict forecast, held-out score, coefficient, price path or cross-tabulation of these inputs with the proposed outcomes was inspected. Prior studies touch the outcomes. Use two Git locks, this protocol with the model specification and then a digest of the generated predictions before calculating scores. Do not change the held-out rule in light of any scores.

## Units and timing

One location per year y. Use [UCDP version 26.1](https://ucdp.uu.se/downloads/). The main flag is any internal armed conflict (UCDP/PRIO type 3 or 4) or any non-state conflict at that location in y. Include each listed GW location. Do not count a foreign government involved only as an additional participant. One-sided violence enters only as history. Absence of a qualifying record is zero in this coding frame. Conflicts need not be over minerals.

Keep [the earlier crosswalk](../continuity/annual_mines.py) with one constant, unique GW code throughout 1999–2020. Carry 2020 forward. Require the same code for each year, skipping missing histories. Add VNM 816 and YEM 678 as in the earlier sensitivity, flag the result with both removed too. Retain single WGI region labels. Use complete population, income, government effectiveness and control of corruption for y−2. Report attrition. The two World Bank governance **estimates**, on their original statistical scale, exclude the political stability and violence indicator as a regressor. Per-capita income in constant purchasing-power terms is a control for development. No financial measure converts to physical supply.

Fit once on 2005–13 for each geographic split. Leave 2014 as a gap. Score each year 2015–25. Exclude **all years of the destination's region** from coefficient fitting. Group World Bank regions into the Americas, Europe and Central Asia, East and South Asia including the Pacific, Middle East and North Africa, and sub-Saharan Africa. For comparison also train on all earlier regions without a geographic holdout. The model can see its test locations' own past histories and international aggregates. The geographic holdout concerns parameter estimation. No annual retraining. The inputs can include earlier outcome years through y−2. The test therefore mimics repeated decisions, not an eleven-year-ahead forecast made in 2014.

## Frozen models

Use the same population for every primary model. Fit binary logistic regression with a fixed ridge penalty of 32 on the sum of natural-log losses (add 16 times the squared coefficient norm). No penalty on the intercept. Choose a moderate shrinkage level before sight of the scores. Standardize on training data with population standard deviations and clip each standardized input to ±4. Omit zero-variance columns. No tuning or variable selection. Publish a digest of probabilities rounded to ten decimal places. Score the same rounded probabilities clipped at one millionth and its complement.

1. **History** uses internal state, non-state and one-sided flags at y−2 and counts of each in y−6 through y−2.
2. **Context** adds log population, log GDP per capita at 2021 purchasing power, government effectiveness, control of corruption, and annual global log real price changes for copper, nickel, lead, tin, zinc, gold and silver from y−3 to y−2. Use the World Bank annual Pink Sheet in constant 2010 dollars. The world components can vary in time but do not disclose future local events.
3. **Physical** adds the mine and refinery indicators for positive reported copper output and log(1 + kg per resident) for each stage. Use [BGS](https://www.bgs.ac.uk/mineralsuk/statistics/world-mineral-statistics/) y−3 tonnes, y−2 population. An absent, ambiguous or unquantified entry contributes no identified output. Report counts for each kind. Treat this as a published footprint. No claim that a blank implies zero physical capacity.
4. **Pressure** adds two interactions of the mine log intensity with changes in (i) real copper prices as in context and (ii) the Chinese refinery-minus-mine gap divided by recorded global mine output, year y−3 less year y−4. This ratio is a proxy for the call on feed outside new national mine production, including recycled material. It can move with supply, inventories and reporting too. Enter the two changes linearly, without imposing a sign.
5. **US comparison** substitutes the US signed gap in the second interaction. **Prices alone** retains only the first interaction above physical. **One-year lead** uses changes ending y+1 for both pressure interactions, with history, control variables and exposure fixed. This is an intentionally invalid predictor to reveal the sensitivity of the story to timing. Use the common test window 2015–23 (the mine series ends in 2024).

## Four calls

All four are strict. The primary comparison is the second one. A tie fails. Fewer than 1,400 paired test rows, fewer than 100 positives or negatives, missing entire regions or fewer than 1,000 paired lead rows leave affected calls open. No joint significance claim.

1. Context improves on history by mean log loss under both holdout designs.
2. With both time and region held out, pressure saves **more than 0.001 natural log units per location-year** against context and improves in at least three of the five regions. The two conditions are one judgment. I chose this threshold to require an improvement beyond a tiny pooled difference.
3. In the same design, pressure beats both physical and the US comparison on mean log loss.
4. Under the same design the lagged pressure model beats the infeasible lead over the common nine years.

Score log loss, Brier loss and calibration by predicted-risk bands [0,.05), [.05,.20), [.20,.50), [.50,.80), [.80,1]. Compare the weighted and equal-region effects, year signs, leave-one-region and leave-one-country-out scores without refitting. Report pressure minus baseline probability direction and the difference after excluding China, the US, Vietnam and Yemen. Inspect squared error and log loss after two observed quiet years in y−3 and y−2. That subset is known at decision time. Separately check true first occurrence after two quiet years y−2 and y−1, a retrospective subset. Neither test identifies first-ever war. Examine outcomes with internal state and non-state flags separately using refitted models with the same splits. These secondary analyses do not alter the calls.

## Limits

The experiment measures predictive value for coarse annual locations in an existing catalogue. It cannot identify local mine violence, a trade threat, the risk of a particular interstate war or the effect of a doubling of AI compute. Exposure can react to expectations, and revised governance measures can include information correlated with the outcome. Holdout labels occur in the same public data used to form valid lags. A result needs fresh, unrevised forward observations before live use. Keep physical data-centre and robot scenarios separate from the historical test.
