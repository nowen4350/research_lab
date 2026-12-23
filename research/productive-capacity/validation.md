# When is a quality check worth paying for?

[Study](README.md) · [Check the numbers](validation.py) · [General result](../../proofs/ResearchLab/Information/Binary.lean) · [Application](../../proofs/Studies/Validation.lean)

A team can automate an order, do it manually, or buy a check first. If the check costs 2, it pays at a bad-order rate of 30%. It loses money at 20%. If all we can defend is a range of 20–40%, a single rule beats both unchecked choices throughout that range exactly when the check costs **less than 1.60** per order.

Make the automation software free and even a free check loses its guarantee of a **strict** improvement. A free signal can always be ignored. In this example the cheaper fallback makes one of the signals too weak to justify switching.

All costs and rates are invented. The result is about expected cost, with the same final quality, volume and completion date. It does not estimate an error rate for any AI system.

## Who pays for a bad order?

An order costs 100 to handle manually. Automating it costs 70 plus a software charge of 10. A bad order requires another 40 of work downstream. Good orders need none. Use the same money units for both teams. The software charge in this example is **per order**. The [design fee](capital.md) is paid once per positive production run.

The choosing team always sees a saving of 20. On a bad order the organization spends 120, a loss of 20. More generally, with a gross saving $S$, fee $F$ and downstream work $R$, strict private gain and strict joint loss on the same order coexist exactly when $F < S < F+R$. [ResearchLab.automation_gap](../../proofs/ResearchLab/Incentives.lean) proves this. With utility equal to negative cost, `preference_reversal` gives the corresponding preference ordering.

A different result, `no_preferred_switch`, requires that the original decision already be a best response and that the chooser's payoff be unchanged **at every action profile**. Holding others' actions fixed, changing only other teams' costs then gives the chooser no strictly preferred switch. A charge back to the choosing team changes the premise. We assume no equilibrium, rational adoption or persistence of the current procedure. The [shared game and preference sources](../../proofs/#economics-source-pins) are pinned to the imported declarations.

## Follow the two possible results

The check runs before the decision and gives green or red. It returns green on 90% of good orders and 20% of bad orders. Let $p$ be the chance an order would need the extra 40 if automated. The amount $x$ saved by automating only on green and $y$ saved by automating only on red are each measured relative to always doing the work manually, **before** paying for a check.

$$x(p) = (1-p)\,18 - p\,4,\qquad y(p) = (1-p)\,2 - p\,16.$$

These are contributions per incoming order. For example, $18=0.9\times20$ includes how often green occurs on good orders. Using the conditional saving again without weighting by the signal frequency would double count.

| Bad-order share | Best cost with no check | Best cost with free check | Cost with perfect information | Most a check could save |
| ---: | ---: | ---: | ---: | ---: |
| 20% | 88 | 86.4 | 84 | 1.6 |
| 30% | 92 | 88.6 | 86 | 3.4 |
| 40% | 96 | 90.8 | 88 | 5.2 |

The last column values this particular imperfect signal. At 30%, a fee of 2 leaves a saving of 1.4. At 20% the same policy costs 0.4 extra. No probability distribution over the possible values of $p$ has been specified. Using the midpoint as an average would introduce another assumption.

## Work backward from the decision

Without a check the best gross saving is $\max(0,x+y)$. A deterministic rule after a binary signal earns one of $0,x,y,x+y$. With a nonnegative check price $f$, the two constant rules cannot win strictly. Choosing automation only on green beats both unchecked choices exactly when **$f<x$ and $f<-y$**. The opposite rule exchanges $x$ and $y$. This proves that a useful signal must make the action change, and that both the saving captured and the loss avoided must cover the price.

Suppose $x(p)=(1-p)a-pb$ and $y(p)=(1-p)c-pd$ for nonnegative coefficients. Both decrease weakly with $p$. For a nonempty interval $[l,h]$ the same green-only rule works for **every** admissible rate exactly when

$$f < \min\{(1-h)a-hb,\;ld-(1-l)c\}.$$

Swap the two pairs of coefficients to test the red-only rule. The better of the two limits gives the strict cutoff. This compares one rule picked in advance with both fixed policies at **each** admissible rate. It is a stronger requirement than a positive average saving under one selected prior. It does not optimize a policy that can learn the rate between orders.

In the first case the green-only limits are 9.2 and 1.6. Waiving the software charge changes the coefficients to $(27,2,3,8)$. At 20% the saving from automating even on red is then positive, 0.8 per incoming order. Always automating ties the best free-signal decision at that rate. There is no nonnegative fee at which a single checked policy has a strict advantage throughout the interval.

## Which check should the lab buy?

Apply this to a decision that relies on a fragile estimate. Interpret the baseline as withholding a claim and the switch as using it. Put the value of using a sound result and the cost of an incorrect use into common units, and measure what the proposed audit would reveal. Sum actual non-overlapping consequences once. Five papers that reuse one forecast are not five independent observations or necessarily five distinct losses. The [dependency graph](../../frontier/knowledge.md) identifies uses to inspect. Its counts cannot supply the payoffs, error probabilities or diagnostic accuracy.

For a finite free menu, `ResearchLab.Information.signal_bounds` combines `oracle_bound` and `free_information`. Nonnegative state weights and an action that minimizes loss in each state give a lower bound. If at least one fixed action exists and each fixed action remains available after the signal, some feasible rule has loss at most that of every fixed action. Probability weights also need to sum to one for the expected-cost interpretation. Queue delays, displaced checks and compulsory follow-up can break the free-menu comparison. See [the slot experiment](../value-of-information/slots.md) and [the failed publication-priority forecast](../replication/).

## What would distinguish the scenarios?

For a bounded pilot, record the check result **before** choosing a method. Blindly audit a sample from both signal groups, including cases that would normally be diverted to manual work. Give the same task to independent workflows with a fixed acceptance standard and follow downstream costs. Observing rework only on selected automated orders leaves the other branch unmeasured. Separate the software bill, the check cost and the actual cost of delays. Freeze the rate interval, signal calibration and target comparison before testing a later cohort. If calibration or the unit cost changes with prevalence, the simple endpoint test no longer applies with constant coefficients.

[National Research Council, chapter 5, Box 5-3](https://www.nationalacademies.org/read/12568/chapter/7) distinguishes perfect and sample information in decision making. [Yang et al., abstract](https://arxiv.org/abs/2612.09562) compare allocation by uncertainty and information value in a synthetic two-stage benchmark. These motivate the comparison. The coefficients, interval and private payment rule here are our scenario choices.

Local arXiv snapshot `reading-04566c8439fd6f69`, title and abstract search `"value of information" "binary"`, returned 11 records with five displayed, newest first. The title-only query `"Blackwell" "experiments"` returned zero. This search omits much of the decision literature and establishes no novelty claim.

## Verification

Run `just verify-capital` to reproduce [the exact comparison](test_validation.py) over 3,024 combinations of signal rates, software charges and closed intervals. It enumerates the four rules and evaluates costs directly on a finite grid, including reversed signals, uninformative signals and ties. Run `just verify-proofs` for the continuous interval statement. The key declarations in `ResearchLab.Information.Binary` are `improves_iff` and `uniform_iff`. `Studies.Validation.conflicting_costs`, `paid` and `waived` prove the applications in real money per order. The [recorded assumptions](../../frontier/lineage/validation.json) keep the invented payment and error model separate from the general comparison.
