# What can 137 decisions to delay reveal?

**Making delay feasible product by product does not make it optimal as a package.** In the [tariff game](tariff-game.md), Washington knows a priority shared by each four-digit product family. We cannot see it. Average the two possible priorities before planning and the reactive concession reward can support delay on 124 of 137 products. Give Washington one benefit per unit of pressure and let it exchange immediate and zero pressure across products. Then even the best choice of that common benefit cannot explain universal delay.

[Original checks](tariff-game-composition.md) · [Continuation costs and counts](bargaining-results.json) · [Later tests](bargaining-challenge.json)

## The local calculation

The [continuation solver](tariff_game_model.py) returns costs after China and the privately informed buyer can react. The [first-choice code](tariff_game_decision.py) takes only costs a, d and f for zero, delayed and immediate pressure. Washington earns u times an unknown real benefit b, less the corresponding cost. Thus delay is a weak best response for the entire closed interval

    2(d−a) ≤ b ≤ 2(f−d).

An inverted interval is empty. A common b works throughout an independent ±e box of costs when the left endpoint plus 4e is at most the right endpoint minus 4e. Equivalently, **a+f−2d ≥ 4e**. When a+f−2d < −4e, for every b and every cost triple in the box at least one endpoint strictly beats delay. Which one can depend on b and the triple. Equality on the latter boundary still permits a tie.

The [timing study](tariff-tree.md#when-can-delay-be-optimal) supplies the [Lean proofs](../../proofs/Studies/TariffDelay.lean) for `Studies.TariffDelay.interval`, `possible`, `reject` and `robust`. The comparison requires three feasible moves, common units and linear benefits. The [tests](test_tariff_game.py) check all eight error corners on 64 cost triples at four radii. Formal algebra cannot establish the options available to policymakers or the empirical size of the errors.

## Priority and the outside option

| Information at the US decision | Cases | Responsive only | Frozen only | Both | Neither |
|---|---:|---:|---:|---:|---:|
| Low priority | 137 | 131 | 0 | 5 | 1 |
| High priority | 137 | 2 | 0 | 0 | 135 |
| Known, pooling both possible states | 274 | 133 | 0 | 5 | 136 |
| Before seeing priority, weight ½ on high | 137 | 124 | 0 | 0 | 13 |

Each entry asks whether **some** b supports delay on that product. For the main known-state comparison give each state half weight. The 274 rows represent 137 observations under two scenarios. Every supported case also admits a nonnegative b. Only two products admit a common b across both priorities in the responsive version, none in the frozen version. Before learning priority, shifting the high weight from ¼ to ¾ reduces responsive support from 136 to 19.

The existence of a delay interval and the optimal action at a given b are different questions. In **all 274 cases** a range of benefits makes the rules pick different actions from the full menu. Its median total length is 0.01449. This range can include a disagreement between no additional pressure and immediate pressure even where both rules reject delay. The [comparison](tariff_game_decision.py) sorts all pairwise indifference points, then sums lengths where the two maximizing moves differ.

With ±0.001 errors, 111 of 274 cases retain robust support and 78 are strictly rejected under responsive rewards. Under frozen rewards the counts are zero and 127. Only 22 cases retain strict disagreement. At ±0.005 there are none. With no zero-pressure option, b only needs to lie below the upper endpoint. **Every** case is then supportable with unrestricted b. At the illustrative b = 0 the restricted menu gives 143 delayed moves versus five. Restoring zero pressure leaves no delayed optimum at that particular b in either model. The optimal move still differs in 143 cases.

The effect also depends on calibration. In the [sensitivity table](bargaining-results.json), halving or doubling the US cost ceiling and refitting gives 77 or 134 responsive-only cases before learning priority. Free disclosure gives 124. Removing the concession reward and refitting makes the two mechanisms coincide, with four supported cases out of 274 and none before learning priority. That refit differs from freezing a nonzero reward at the historical pressure.

## What if delay itself reveals priority?

This additional check came after scoring. Keep the priority common inside each of 94 families. Allow the benefit to vary by product. For each family choose whichever priority explains more delays. Then impose a **single benefit across all products**. At a candidate benefit count the intervals containing it under each priority and select the better priority per family. It suffices to check left endpoints because moving down to the largest active left endpoint preserves all active intervals.

| Minimum unexplained delays out of 137 | Product benefits, exact | Common benefit, exact | Product benefits, ±0.001 | Common benefit, ±0.001 |
|---|---:|---:|---:|---:|
| Responsive | 1 | 67 | 0 | 49 |
| Frozen | 132 | 135 | 22 | 39 |

Here the errors can be **favorable**. Raising endpoint costs and lowering the delayed cost expands each side by 4e. The two rows reverse order under a common benefit and ±0.001 errors. To admit every delay, the minimum favorable radius with free product benefits is 0.000099 versus 0.002602. Under one common benefit it is 0.004756 versus 0.003894. For this last bound intersect the intervals inside each family at each priority. Try each candidate maximum lower endpoint, taking in each family the largest upper endpoint still available. Divide the smallest positive gap by eight, or use zero for an overlap.

With exact costs and flexible benefits, 92 families can accommodate all their delays only at low priority in the responsive version. One accepts either state and one accepts neither. In the frozen version just four families accept any state. Thus assuming optimal free choice and then mixing priorities equally among the observed delays would require additional justification. Equal conditional Chinese predictions do not imply equal fit to both governments' joint choices.

## One date or many

**One common date.** Before learning priority, average each cost over 137 products and both states. The benefit interval is [0.004984, 0.008480] for responsive rewards. The frozen lower bound −0.005842 exceeds the upper bound −0.018300. Both calculations include retaliation at zero local pressure. Giving high priority more than 58.72% weight empties the responsive interval. The frozen interval stays empty over the whole range. Across all shared-state assignments, responsive slack ranges from −0.00828 to 0.01177. The frozen range is −0.01045 to −0.00201. These extrema sum the family-wise minima or maxima.

In the [illustration at b = 0.006](tariff-game.md#what-the-identical-fit-conceals), delay beats zero by only 0.000508 in the responsive model. Allowing errors on those two costs in opposite directions leaves delay weakly optimal up to about ±0.000254. Even the most favorable common b, the midpoint of the interval, tolerates only ±0.000437. The [aggregate test](test_tariff_game.py) recomputes both thresholds from the stored mean costs.

**Independent dates.** Before learning priority, a single benefit would have to belong to every local interval. Even the responsive version needs b at least 0.02302 and at most −0.01722. Binding all products to one date removes profitable deviations.

**Fixed total pressure.** Keep the 68½ units implied by universal delay. Remove pressure from i and accelerate j. Common benefits cancel. The saving is dᵢ−aᵢ+dⱼ−fⱼ. Every feasible reallocation decomposes into disjoint exchanges under the additive assumption. Of 18,632 ordered exchanges, 6,619 reduce expected cost before priorities are known under responsive rewards and 14,697 under frozen rewards. Exact optimization over totals saves 0.20154 or 0.93373 units with 48 or 68 exchanges respectively.

An exchange remains cheaper for every priority assignment in 336 cases under the responsive rule and 5,986 under the frozen rule. Just **nine** work under both. The strongest lower bound is 0.002654. Each exchange exposes four cost entries to error, so none survives ±0.001. Restrict to the 93 delayed products above the US share threshold in 2018 and six exchanges still work at zero error.

## Can several changes hedge the unknown rule?

This [additional search](tariff_game_package.py) followed the single-exchange result. Commit one package before learning either priority or the common reward rule. Maximize the **minimum total saving** over both rules and every priority assignment. No randomization. Each product still has one pressure, each family one priority.

| Eligible reallocations | Best guarantee | Exchanges in one optimum | Largest error threshold for any strict improvement |
|---|---:|---:|---:|
| All 137 products | 0.004520 | 3 | 0.000664 |
| Above the 2018 threshold only | 0.004499 | 6 | 0.000664 |
| Preserve each family's pressure | 0.004320 | 6 | 0.000448 |
| Let reward rules vary by product | 0 | 0 | 0 |

The last row permits a different unobserved reward mechanism at each product. Given a proposed change, the adverse rule can select the larger cost at its new endpoint. Both rules have the same delayed cost. No fixed reallocation guarantees improvement under that freedom, even with exact costs.

The largest family has six products. Enumerating its choices and those of the other 93 families uses 1,368 local profiles instead of enumerating three moves for every product jointly. For each profile keep its pressure change and two savings, each minimized over the family's priority. Add across families at the same total pressure. A partial sum dominated in both savings can be discarded. A nonnegative weighted average bounds the smaller saving from above. The solver uses optimum weighted sums of the remaining families to prune, preserving the unresolved integer choices. An unpruned trial exceeded 150,000 partial sums.

For m changed products, subtract 2me from the guarantee. A positive solution at e supplies a larger attainable threshold by dividing its unperturbed saving by 2m. Repeat until no strict improvement remains. The finite search is exact on the stored binary costs. The [independent mixed-integer check](tariff_game_milp.py) agrees to within 10⁻⁹ units in 11 solves. [Generated tests](tariff_game_exercise.py) compare 144 small menus with complete enumeration of moves and priority assignments. The thresholds describe uncertainty in modeled costs. They give no empirical error bound.

## Does the rule have to be fixed before a draw?

This exploratory comparison uses the **same locked continuation costs**. Suppose Washington can commit before knowing priority to a lottery over packages, each with exactly 68½ pressure units. The two governments and buyers learn the realized moves and play the original continuation. Compare expected savings against all-delay under the least favorable family priorities and reward mechanisms. A guarantee in expectation can include losses on particular draws. There is no evidence Washington could make this commitment.

| When the reward mechanism is fixed | Best lottery over single exchanges | Best unrestricted lottery | Error threshold |
|---|---:|---:|---:|
| One rule before the draw | 0.007078 | 0.019993 | 0.001770 |
| One per family before the draw | 0.007003 | 0.016354 | 0.001751 |
| One per product before the draw | 0.001399 | 0.004953 | 0.000350 |
| Each product can switch after the draw | −0.000125 | 0 | 0 |

Consider a toy two-product case. For either product removing pressure saves three and accelerating loses one under one rule. Under the other rule the savings switch. With a fixed assignment of rules to products, randomizing equally between the two balanced exchanges saves one per product in expectation. With advance knowledge of the realized exchange, an adverse choice of each rule can make both changes lose one. This [generated check](tariff_game_exercise.py) illustrates why the order matters. In the last row of the real calculation, priority still stays fixed. Only the reward rule can select the more costly endpoint after seeing the move.

The error threshold needs just the **single-exchange** value. Split every realized package into disjoint exchanges. Give each exchange the probability of its parent package, then normalize by the expected number of exchanges. For any fixed environment, the new lottery's saving is the original expected saving divided by that same number. This also works for the last row because the greater endpoint cost can be taken separately on every product. The adverse error can simultaneously reduce every delayed cost and raise every other cost by e, losing 4e per exchange. Some lottery therefore guarantees a strict gain exactly when the single-exchange optimum exceeds 4e. If no improvement is possible, keeping all delays secures zero.

**Can one plan survive doubts about the calibration?** Keep one global rule. Restrict exchanges to the 93 above-threshold products and the best single exchange lottery still guarantees 0.006461. Return to all 137. Choosing one lottery before knowing whether reports are dated, absent, broad or free cuts the single-exchange guarantee to 0.003800. Also allow the alternate cost ceilings and zero reward, each under its original reporting assumption. A single lottery across these seven specifications and both reward rules guarantees at best 0.002988 for one exchange or 0.006999 for unrestricted packages. These calculations compare each plan to delay under the same specification. **At ±0.001 the main common-rule lottery survives, but no lottery survives either set of calibration doubts.** The alternative specifications have different observed fits.

Calibration can reverse even the adverse last row. Halving the US cost ceiling and refitting allows a one-exchange lottery to guarantee 0.005884 with product rules chosen after the draw. Doubling it gives −0.000063. Neither ceiling is measured.

The [linear program](tariff_game_lottery.py) allows separate probabilities for draws with k exchanges. Within each k assign exactly k products to zero and k to immediate pressure. Fractional assignments split into whole schedules by repeatedly matching products to available slots. [Independent rational bounds](tariff_game_bounds.py) rescore those schedules, taking the minimum over every allowed configuration. For an upper bound, construct an admissible distribution over rules and priorities and maximize total savings against it by tracking the pressure balance. No lottery can beat that best pure response in expectation against a fixed distribution. If the bound is loose, add the response's exchange count and solve again. Each reported value requires a gap below 10⁻¹⁰ and the same rounded digits at both bounds. The tests also solve 40 small games directly from the full payoff matrix.

## Where the choice set can fail

The [August US notice, p. 2](https://ustr.gov/sites/default/files/enforcement/301Investigations/Notice_of_Modification_(List_4A_and_List_4B).pdf#page=2) places imports with a Chinese share of at least 75% on the later list. Projecting that split to 2018 six-digit BACI shares gives 895 of 899 early-only and 93 of 137 delayed products on the expected side. Predicting early throughout gets 899 of 1,036 right against 988 for the rule. Within five percentage points of the cutoff the rule gets 36 of 43. Using 2017 instead gives 889 and 91 correct. These are different aggregation levels and potentially different reference periods. The notice also describes removals for health, safety and other reasons. We cannot infer free discretion from a proxy mismatch.

Among the 93 delayed products above the 2018 cutoff, 90 of 186 product-states support delay only with responsive rewards, four under both rules and 92 under neither. If the threshold itself dictated those delays, none of these counterfactual options need have been available.

All package comparisons require comparable units, feasible exchanges and separable continuation losses. A national concession, a budget measured in trade value, a common capacity constraint or a binding timing rule could invalidate them. The useful next evidence is the exact pre-decision import-share calculation and which exceptions were permitted, followed by records of offers and reactions to an actual change in timing.
