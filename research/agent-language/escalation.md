# What should get a second reading?

**A reader can be wrong without hesitating.** On [480 generated statements](cohort-results.md), the checker using only cohort totals made nine wrong decisions. Reviewing every abstention left all nine errors in place. Checking the underlying category counts on the first pass avoided these errors.

This is a retrospective experiment on an already graded sample. The second reader is a program with a [grammar repair](wording.py) developed on these same items. Its perfect recovery here cannot establish its accuracy on new writing. No model calls or independent readers were involved.

## Where the work went

Each first reader labels the statement supported, contradicted or unresolved. One uses the smaller total to bound possible overlap. The other uses the smaller count **within each category**, then adds those counts. Both apply the same original grammar. The second pass uses categories and the repaired grammar.

| Statements selected for the second pass | Second checks | Correct after starting with categories | Correct after starting with totals | Wrong after starting with totals |
| --- | ---: | ---: | ---: | ---: |
| None | 0 | 240 | 231 | 9 |
| All abstentions | 240 | 280 | 271 | 9 |
| Unparsed sentences | 80 | 280 | 271 | 9 |
| Unparsed with two distinct source IDs | 40 | 280 | 271 | 9 |
| Previous group plus every conditional bound | 200 | 280 | 280 | 0 |
| Everything | 480 | 280 | 280 | 0 |

There were 280 decidable statements. All rules left the other 200 unresolved. Those included claims about actual participant sharing, which cannot be established from category totals. The nine errors were six false acceptances and three false contradictions from just three report pairs. The category checker had no errors among its decisions on this set.

Two source IDs can flag a statement worth rechecking. They cannot establish what the statement means. Forty checks on randomly selected abstentions would recover an expected `40 × 40/240 = 6.67` decisions. Selecting the unparsed statements with two IDs recovered 40. We chose this rule **after seeing the failures**. All the recovered statements use the same grammatical construction.

## Do fewer second checks save money?

Let $c$ be the cost of the first check and routing, $r$ the cost of a fresh second check and $h$ the number sent on. At equal accuracy, two stages cost less than applying the second check directly when

$$480c + hr < 480r.$$

With 40 second checks that requires $c/r < 11/12$. With 240 the cutoff is $1/2$. The two programs share code, so even 40 second checks may waste time. This calculation assumes no reuse, equal cost per item and no batch effects. We measured calls selected, with both passes available for offline scoring. We made no measurement of a professional reader's time or of paid model costs.

## Next independent test

Keep [the question](../../frontier/questions.md#agents-cost) open. Before collecting any new labels, specify the source families, review budget, units of time, cost of wrong decisions and acceptable uncertainty. Reserve all variants of one source family together. Have independent authors record the meanings of their claims, including ambiguous and unsupported claims, without seeing the grammar.

- Freeze predicted value, routing choices and contingent responses before opening the independent judgments. Include a checklist, each reader alone, deferral on abstention, deferral with an audit of confident decisions and full review.
- Collect the second answers on the whole evaluation set for scoring. Charge each policy for the evidence it would open, including lookup, verification, failures and delay. Compare correct decisions at equal cost and cost at equal error limits.
- Record false acceptances, false contradictions, unresolved statements, necessary abstentions and disagreements. Check whether the predicted savings match the actual savings by source family. Include one family at a time in the error analysis. Keep all individual statements, ratings and reviewer identities private.

Run `just verify-cohorts` with the original private files. [The replay](escalation.py) verifies the sealed first decisions. Routing sees only the sentence and the first checker output. [Aggregate counts](escalation.json) and [tests with invented sources](test_escalation.py) need no source archive to read.
