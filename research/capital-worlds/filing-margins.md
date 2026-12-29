# Four answers can change the adjusted sign

[Main comparison](filing-signals.md) · [Applicant evidence](filing-pooling.md) · [Results under support](filing-pooling.json) · [Exact counts](filing_support.py) · [Four-answer construction](filing_switch.py)

**On either list, four missing answers can separate two completions giving opposite adjusted associations with approval.** The two completions agree on the observed applications, every disposition, and the entire claim-by-grant table within every applicant and every product. This is an identification check constructed after scoring. It predicts no new decisions.

## Which variation is left?

For the first document of each applicant and ten-digit code, let x indicate a statement of no comparable source and g a grant. Consider independent logistic decisions with log odds α(applicant) + γ(code) + βx. The model allows an arbitrary tendency to win by applicant and by code. It requires a common effect of x and assumes no additional dependence after conditioning. Common articles, correlated decisions, differential disclosure or selection on the decision can violate the model.

Condition on the observed filing graph and both sets of grant totals. Let A contain all grant vectors h with those totals. With T(h) = Σ hᵢxᵢ, the probability of the observed assignment is

    exp(β T(g)) / Σ_{h in A} exp(β T(h)).

The applicant and product effects cancel. The log likelihood slope at zero is T(g) − mean T(h) under uniform assignment. It measures an excess count of grants on claims. A positive slope favors a positive coefficient locally. Below, a log gain compares conditional odds 3 against uniform odds 1 for the entire assignment. This reverses the direction of the [earlier allocation test](filing-answers.md#a-fresh-repetition), which moved statements and held decisions fixed.

To see which decisions can move, point a grant from applicant to product and a denial back. A directed cycle can flip. Every feasible difference is balanced and decomposes into cycles. The same logic applied to [answers at fixed answer totals](filing-pooling.md#how-much-is-left-after-controlling-for-the-applicant) gave four movable answers, all on denials. Here the question is about **grant totals**.

| First-filing population excluding pilots | Records | Movable grants or denials | Feasible grant assignments |
|:--|--:|--:|--:|
| Linked forms, both lists | 1,396 | 0 | 1 |
| Add all PDFs lacking the native fields | 2,178 | 16 | 8 |
| Allow every delivered PDF | 2,270 | 18 | 12 |
| Every delivered PDF, List 1 alone | 1,825 | 0 | 1 |
| Every delivered PDF, List 2 alone | 445 | 4 | 2 |
| All attempts, List 1 alone | 2,868 | 121 | 34,063,140 |
| All attempts, List 2 alone | 736 | 22 | 39 |
| All attempts, both lists | 3,604 | 269 | ≥1,328,462,460 |

Pooling imposes common name effects across lists. The last bound multiplies the two separate counts. Each of their combinations remains feasible after pooling. The full pooled table exceeded the exact counting budget. Its bound suffices here.

Even perfect extraction from **every file in hand** would leave a conditional upper tail of at least 1/12 under the uniform model. This remains a counting limit for any subset of those PDFs. Extend any assignment on the subset to the larger set by restoring omitted decisions unchanged. Different assignments remain different. With applicant effects separate by list there are only two assignments in all. Selecting the subset using decisions can also invalidate the reference law.

Among the 18 movable decisions in delivered PDFs, ten have linked responses. Seven lack the fields and one fails the code check. All 256 completions of the remaining eight give log gains between −1.897 and +1.532. Eight completions leave T constant. The minimum recovery needed to complete a single cycle is one missing answer across lists, or two for each list separately when all attempts are available. A cycle need not change T.

There are 1,334 further attempts without a delivered attachment. Adding any **one** to all delivered records can admit up to 57 assignments when names are pooled. Only five could allow a one-sided tail below 0.05 even under the most favorable binary completions. None could do so with separate applicant effects by list. These are resolution calculations. The tail areas of scenarios deliberately chosen for their fit have no significance interpretation.

## Can the same summaries lead to different answers?

A simple unrestricted stress assigns every missing statement to match the grant, or to oppose it. For every h, (hᵢ−gᵢ)xᵢ is minimized by xᵢ = gᵢ and maximized by xᵢ = 1−gᵢ. This proves sharp bounds on the likelihood gain at odds above one. They range from −22.82 to +12.91 nats on List 1 and −5.00 to +2.68 on List 2. Even when pooled, the observed assignment maximizes T under the first completion and minimizes it under the other. Only two assignments tie for that maximum and 27 for that minimum.

A harder check constrains both completions much more tightly.

1. Keep every observed statement. Within each category of missingness and each decision, give the missing group the positive rate of linked forms with that decision on that list, rounded to the nearest count. This assumption defines illustrative totals.
2. Hold fixed the number of positive statements among grants and among denials **separately for every name and every ten-digit product**. A nonempty difference requires at least four changed answers. In a simple bipartite graph the smallest balanced change is a rectangle. For example, two applicants each filed on the same two codes. All four decisions agree. Put two claims on one diagonal or on the other, retaining the retrieval categories' counts.
3. Enumerate such rectangles in the missing records. Let πᵢ be the exact fraction of feasible grants assigning a win to i. At fixed margins the slope is Σ(gᵢ−πᵢ)xᵢ. Choose the rectangle with the largest absolute slope difference. Fill other missing responses identically in both worlds in digest order, then swap within each retrieval and disposition cell to center the two slopes around zero. Stop when no single swap brings their midpoint closer to zero. Recheck every constraint.

| Hypothetical full reconstruction | List 1 | List 2 |
|:--|--:|--:|
| Eligible rectangles / those changing the slope | 229 / 13 | 25 / 2 |
| Claims among grants in both completions | 577 / 793 | 180 / 219 |
| Claims among denials in both completions | 1,287 / 2,075 | 312 / 517 |
| Slope at zero, first / second completion | +0.375 / −0.376 | +0.256 / −0.359 |
| Fitted conditional odds ratio, first / second | 1.078 / 0.930 | 1.558 / 0.471 |

All one-way applicant and product contingency tables are identical between the two versions of each list. The adjusted signs differ because the full graph gives the four positions different probabilities of receiving a grant under the null. These are existence examples. They involve small differences in counts and do not imply that four arbitrary errors reverse an estimated effect in the readable sample. The readable sample alone gives a flat conditional likelihood.

## Other ways of comparing

On linked first filings, shortening to eight digits allows 22 edges to move across 4,560 grant assignments. Shortening to six allows 36 across 583,680 assignments. T is still constant in both cases. Using the alternative name rule at ten digits leaves zero movable decisions.

Include the selected repeats as a stress. There are 1,627 readable documents among 4,294 attempts. Of 1,429 applicant–code pairs, 44 have both decisions and only **two** also have both answers, covering nine documents. Conditioning on each pair's grant count gives the same distribution of T as conditioning on the two sets of margins separately here. Uniform allocation gives relative frequencies 2, 3 and 1 at two below, one below and the observed overlap. The upper tail is 1/6. The gain at odds 3 is 0.993 nat in total. These are selected documents, including repeats deliberately taken from opposite decisions. The [locked paired comparison](filing-answers.md#a-fresh-repetition) used one readable filing per side.

## Computation

The exact counter eliminates one graph vertex at a time, retaining partial grant totals at its neighbors. A polynomial records allocation counts by overlap. Coefficients are integers packed without carry. For the slopes a second pass propagates first derivatives by the product rule. The [tests](filing_exercise.py) compare both calculations and minimum recovery to exhaustive assignments on 65 generated graphs, including parallel edges. Minimum recovery uses shortest directed cycles, charging more for one unknown than for any cycle length. For the pooled extreme completions, charge each reversed edge its decrease in T, or the opposite for a minimum. Bellman–Ford verifies absence of a negative cycle. All ties use only zero-cost cycles, whose allocations can be counted exactly.

An [independent count](filing_assignment_check.py) starts directly from the two registers. Force assignments wherever an applicant or product has all grants or all denials. Branch on the remaining margin with the fewest possible subsets, propagate the implied decisions and reuse identical remaining problems. This check reproduces both per-list totals and the exact inclusion count for each of the 121 and 22 movable decisions. It needs no application answers or fitted model.

The most valuable new material would connect otherwise inaccessible filings on these cycles to **independent sourcing evidence for the exact article**. Recovering more copies of the same applicant's statement or a better aggregate tally alone need not distinguish what the agency learned.
