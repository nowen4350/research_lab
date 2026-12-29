# Does earlier redirection predict a return?

This is a second product test after seeing the [original results](trade_signal_results.json) and the Japanese exercise. All BACI years have been processed for that work. The groups here share country, years, suppliers and shocks with it. We counted their earlier losses through 2021, without scoring them in 2022–24. The two vehicle probes fall outside both menus. This is a test across products with retrospective access to one revised archive.

## Hold out the extra products

In the same 2017 export concordance keep HS6 groups where **every** ten-digit entry maps to a six-digit numeric manufacturing industry (NAICS 31–33). Remove all 3,836 original products. The remaining 819 include mixed industry mappings and groups outside the original 2017 sales and establishment screen. A 2017 sale is optional. Keep the [original timing, measurement and eligibility](trade_signal_protocol.md#population-and-timing) for both samples.

Commit this protocol and the prediction code, then one digest covering all three years before scoring anything on the expanded sample. Read the expansion only through 2023 to freeze the predictions. Use t−2 and t−1 as inputs for t. No fitting on any of the extra products. Fit the original frozen models on the same 2019–21 original China sample. The only baseline permitted to update is the original menu's complete-case full rate in t−1. All predictions are made for all eligible lines before selecting actual losses.

## New candidate

Consider non-US origins shipping to China in **both** preceding years. For each origin compare mass at this destination and mass of the same HS6 going elsewhere, excluding China, the US and Japan as before. Require complete Chinese outside weights in both years for these comparisons. If the earlier level is unknown, assign zero and use the original local gap flag.

1. Sum positive contractions in shipments to China separately from positive expansions. Add their two log(1 + kg / prior US kg) transforms to **local** as a baseline called **turnover**. Include the share of prior outside kg from continuing origins with both elsewhere weights complete.
2. For those complete origins, take the smaller of each contraction and the same origin's positive increase elsewhere. Sum these quantities. Do the same for expansions and simultaneous decreases elsewhere. Add both transformed sums to turnover for **redirection**. Use the same ridge fit, with no chapter indicators in either addition. Other sales can be contractually locked. A return to an earlier allocation is only a possibility.
3. For an additional mechanical benchmark, reuse the [Japanese threshold calculation](trade_signal_japan_protocol.md#models). For each original China training loss with positive outside base keep its paired proportional US drop and net outside growth. Apply both to the new line's starting masses. Average the resulting full indicators. Use the frozen pooled rate for a zero outside base.

## Decision

For **full** on the 819 extra products the primary comparison is redirection against the best of the six original simple baselines, turnover, previous-year rate and the mechanical rule. Use the [same Brier improvement and chapter tests](trade_signal_protocol.md#what-would-change-the-prior), including the 0.002 threshold, positive lower endpoint and wins in two years. Also give its paired gain against turnover alone. Report the old supply model and outcomes for loss risk and following-year coverage as secondary. Use the original menu as an explicitly post-hoc comparison for the new indicators.

Finally, among full losses ask how often a same-origin shipment increase coincides with a decline elsewhere large enough to cover it. Credit only the common part, demote incomplete elsewhere changes to zero credit and debit every outside decline. Restrict further to the amount previously observed moving in the opposite directions. These are accounting stresses. Inventory, common shocks, customer changes and mix can cause the same pattern. None of these establish a particular source, shipment, attainable quantity or qualified buyer.
