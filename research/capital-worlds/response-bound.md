# Could any uniform concession cost rescue the tariff ranking?

[Original tariff study](retaliation-transfer.md) · [Bargaining rule](retaliation-evidence.md#strategic-identification) · [Certificate](response-bound.json) · [Graph](../../frontier/lineage/response-bound.json)

**No choice of two common parameters could have put this bargaining game ahead of the simple control on China's observed 2025 tariff menu.** We allowed the researcher to see the answer first, then set both the upper limit of US concession costs and the value of securing a concession. This is a bound on one model family. Changing the shape of the cost distribution can reverse the comparison.

## What can be changed

Use the [original historical reconstruction](retaliation-protocol.md#scoring-and-stress). Within a two-digit chapter pair each selected six-digit product with every omitted one. Count a win if the selected product scores higher, half for a tie. Give each informative chapter the same weight. China's joint February and March menu yields 8,123 pairs in ten chapters. Canada's first order yields 17,392 in 38. The comparison uses the best frozen simple rule in each market. The Chinese rule uses trade, exposure, end use and prior listings. Canada's also includes the static net payoff.

| Market | Game as published | Attainable after tuning | Upper bound on any tuning | Simple control |
|---|---:|---:|---:|---:|
| China | 0.623960 | 0.628489 | 0.628689 | **0.629396** |
| Canada | 0.689908 | 0.703067 | 0.703116 | 0.703067 |

Upper bounds round up at six places. For China the game loses by at least 0.000707. For Canada a gain above 0.000049 is impossible. Neither can reach the [original 0.020 hurdle](retaliation-protocol.md#scoring-and-stress). The differences with the controls are small. The value of the calculation is to rule out parameter tuning as a way to clear the hurdle.

Hold the exposure index V, net payoff N and control B fixed. B is the original control score before adding the game, not the gross US sales used in constructing that score. The targeting government scores individual products using public signals. Washington then learns a cost drawn uniformly from zero to H. If a concession would avert more than this cost, it concedes. The policy relieves 40% of exposure. The targeting government values that concession at R. The model adds up to

    score = B + N + (R − 0.4 N) q
    q = min(1, 0.4 V / H).

Each market may have its own **H > 0 and R ≥ 0**, common to products in that market. No upper cap on R is imposed. The original H = 1 and R = 2.5 came from a scenario. The attainable examples use (0.25, 1.02) for China and (10,000,000, 0) for Canada. The latter almost eliminates concessions. We have no estimate of either government's actual valuation.

The earlier [rank ceiling](retaliation-evidence.md#strategic-identification) held the rule fixed and varied the labels. This calculation holds the labels fixed and varies the rule. The original menu and ranking metric remain crucial. Only 8.61% of the listed Chinese import bill entered the [manufacturing menu with dated sales](retaliation-transfer.md#what-beijing-chose). The rankings cannot establish the intent behind the national policy.

## What breaks the result

Suppose instead that Washington's concession cost is a known constant. At R = 2.5 a concession then occurs exactly when V reaches a cutoff. We searched for a favorable cutoff after seeing the results, then rounded it to 0.284. The implied cost is 0.1136 in the model's units. As a comparison, pay the same bonus at that cutoff without relieving any remaining burden.

| Market | Fixed cost | Bonus alone | Fixed cost with cutoff 0.285 |
|---|---:|---:|---:|
| China | 0.631540 | 0.628288 | 0.615860 |
| Canada | 0.699255 | 0.703907 | 0.699255 |

The Chinese advantage over the simple control is just 0.00214. Removing one chapter can turn that into a 0.01268 loss. Moving the normalized cutoff by a thousandth also reverses the sign. Canada's comparison points the other way. A common cost is a **counterexample to extrapolating the bound**, with little support as a predictive rule.

This was an exploratory search following the published losses. We inspected a parameter grid, then tightened the numerical bounds and tried a step response. No held-out confirmation is claimed. A useful next observation would be the actual response to a dated concession demand, including cases of refusal. A package negotiated across multiple products, different effects on buyers or individual political vetoes would require a different payoff model.

## How the bound works

Our [solver](response_bound.py) uses exact integers and rational breakpoints. A grid alone could miss a narrow interval where many pairwise rankings reverse.

1. Write t = 0.4/H. For t ≤ 1 no product saturates. At fixed price R t the pair difference is affine in t. A nonnegative value inside a cell implies a nonnegative endpoint.
2. For t ≥ 1 write x = 1/t. Multiply the difference by positive x. Each response term now involves min(x,V), so a winning pair has a witness at a cell end or either of the two vulnerabilities inside it. The common price here is R. Every recorded vulnerability, including rounding slack, exceeds 10⁻¹². Below that x all responses are saturated and the scores equal those at 10⁻¹².
3. For each candidate point the condition that a pair can tie or win is linear in the nonnegative price. In each cell allow each pair its own most favorable point, **keeping the same price for every pair**. Count even potential ties as full wins. These relaxations can only raise the upper bound. The union for one pair can cover all prices, none, a lower ray, an upper ray or both rays. Merge overlaps before counting.
4. Sweep the price endpoints. Include new rays before removing expired ones at the same price. Zero and the roots of rising lines suffice, including when the best region extends to infinity. Sum weights as integer multiples of a common denominator. Split any cost cell whose bound is too loose, up to 12 bisections. The target values 0.6287 and 0.7032 were chosen after testing coarser bounds. All cells passed. The largest bound anywhere is an upper bound on the true optimum.

The saved [cover](response-bound.json) lists regime, left and right coordinates scaled by 10¹², and covered weight in units of the market's integer mass. It has 29 cells for China and 13 for Canada. The upper calculation allows a 10⁻⁹ change to each control, enough for half a unit of its last decimal and a possible output tie. It allows 10⁻¹² changes to both V and N. A score increases with N because 1 − 0.4q ≥ 0.6. At fixed N it is affine in q, so either endpoint of each vulnerability range suffices. This accounts for numerical rounding. It says nothing about economic measurement error.

## Checks

Run `just verify-response-bound` for the public checks and small decision problems. Run `just verify-response-bound-data .local` to refit the two dated samples, check the [prediction commitment](retaliation-lock.json), reconstruct the menus and reproduce every cell, witness, step and omission result. Use the 29 [policy and predictor inputs](retaliation-inputs.json) in `.local/retaliation-transfer/v1/inputs/` and 13 [older classification and policy inputs](target-inputs.json) in `.local/tariff-test/v1/`. Use `just replay response-bound-v1 response-bound`, `just replay response-bound-v1 response-bound-data` and `just replay response-bound-v1 knowledge` for the [pinned checks](../../releases/response-bound-v1.json). Only the second needs the 42 inputs. They match the corresponding originals in the [tariff release](../../releases/retaliation-transfer-v1.json).

The [tests](test_response_bound.py) include direct comparisons across 384 price and cost settings, a separate small line-intersection oracle, tied prices, invalid covers and unbounded rewards.

Run `just verify-proofs`. In [RankEnvelope](../../proofs/ResearchLab/Information/RankEnvelope.lean), `ResearchLab.RankEnvelope.contact` proves the endpoint reduction for any finite list of signed capped terms. `price` proves a common price can move to zero or a rising root without losing any winning comparison. In the [application](../../proofs/Studies/ResponseBound.lean), `Studies.ResponseBound.unsaturated`, `saturated`, `pair_contact` and `net_monotone` justify the two scales, the two-product reduction and the rounding direction for net payoff. The [Lean reader](../../proofs/CheckResponseBound.lean) checks complete interval coverage and the comparison with the reference score using the published integer masses. Python computes the masses from the inputs. Lean does not verify the underlying records or the Python implementation.

Local title searches on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no date restrictions, found no hits for “rank aggregation parametric” or “tariffs retaliation”. “Maximum rank correlation” found two records. [Shin and Todorov](https://arxiv.org/abs/2009.03844) give an exact mixed-integer approach to optimizing rank agreement. We use the particular clipped response above to construct an upper bound. The search is too narrow for a novelty claim.
