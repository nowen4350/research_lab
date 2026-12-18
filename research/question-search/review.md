# Which missing judgment should a reviewer check first?

**Start with one of the five papers that can each erase one case of the observed lead on their own.** If the first four of these all receive the same binary answer, stop. Four definite matches erase the lead even under the most favorable remaining answers. Four misses preserve it even under the least favorable ones. Mixed answers can require all nine reviews.

This is an exploratory calculation after the [60-case search](README.md). No new relevance judgments have been collected. We ask one narrow question. Would the question rule still beat summary alone on these cases if every paper were assessed? A tie counts as no. Answering this cannot settle the comparison with the wrong-question control, the size of the effect, or its value to a patient.

## From search to a decision

Of 24 unjudged pairs, 15 cannot change the difference. An example is a case where both lists already contain a definite match. For the other nine, code a definite match as one and any lower grade as zero.

- In five cases a single missing judgment can take one success away from the lead. Call those answers $s_1$ through $s_5$.
- In one case, a paper unique to the question rule ($g$) adds a success only when a paper shared by both lists ($a$) misses.
- In another, a paper unique to summary ($l$) takes one away only when a different shared paper ($b$) misses.

The completed difference in successful searches is

$$D=3-\sum_{i=1}^5 s_i+g(1-a)-l(1-b).$$

The private verifier checks the equation against both original reading lists for every one of the 512 assignments. The public version contains no case IDs or article IDs.

## When can we stop?

After every answer, compute the smallest and largest possible $D$. Stop if the smallest is positive or the largest is at most zero. Otherwise try each remaining question and both possible answers. The shortest path to a decision needs **four reviews**. Even the best strategy needs **nine** in the worst case. Neither bound requires a probability model.

For the expected effort, charge one review per answer. The adaptive policy minimizes the expected number of reviews remaining, including later choices. The comparison policy draws uniformly from remaining pairs. Both stop as soon as the sign test is settled. We sum over all possible answers and orders exactly.

| Assumption about missing grades | Random order | Choose after each answer |
| --- | ---: | ---: |
| Independent, 50% definite | 7.34 | 6.05 |
| Independent, 10% definite | 6.23 | 4.44 |
| One unknown shared rate, uniform prior | 6.76 | 5.18 |

These are illustrative assumptions. The benchmark's missing judgments may be systematically different from the observed ones. In the last row, conditional on a common rate $p$, answers are independent. Integrating over $p$ gives each particular assignment with $k$ positives weight proportional to $k!(9-k)!$. An observed answer updates expectations about the others. All three models start with the same group of five. A wrong probability model can cost extra reads, but it cannot make this stopping rule accept an unresolved result. That guarantee assumes accurate answers.

## Run without the warehouse

From the repository root, `python3 research/question-search/review.py` prints the bounds and expected counts as exact fractions. [Tests](test_review.py) replay every assignment under all three models. The [general decision planner](../value-of-information/) gives the same expected costs when any mistaken decision costs more than reviewing every pair in every weighted world.

## Prepare a private review

After [reproducing the search](README.md#reproduce), the coordinator can verify the reduction and request one paper at a time. Keep the assignments, paper IDs and judgments private. Share only the case, question and source with an independent reviewer. Hide the algorithm, rank and interim result. Use the [original relevance criteria](https://trec.nist.gov/pubs/trec24/papers/Overview-CL.pdf), including full articles. Record unavailable sources and disagreements separately. An unavailable source stays unknown.

```bash
mkdir -p "$RUN/round-1"
python "$STUDY/review.py" --verify "$RUN/inputs" "$RUN/predictions.json" "$RUN/grades" \
  --next "$RUN/round-1/review.json"
```

The output file contains one item with `year`, `topic` and `pmc`. Keep a separate `review-answers.json` array with those integer fields and a boolean `definite` for each resolved pair. Re-run with `--answers "$RUN/review-answers.json"` for updated bounds. If `done` is false, add `--next` with a fresh path. The default order assumes a 50% rate. The other `--model` choices change only which review comes next. No command modifies the original judgments or the frozen result.

Before involving readers, freeze how to handle ties, unavailable sources and disputes. Measure actual reading time and agreement separately from the modeled number of reviews.
