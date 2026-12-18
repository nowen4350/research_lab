# Learning which paper to review next

**The first few answers can change the best reading order.** In the [30-case ICU search](transfer.md), knowing the question type found a definite match in 11 cases versus nine for the summary alone. Of 50 ungraded case–paper pairs, 27 in ten cases can change the difference. Should we first check a potential gain or a potential loss?

This is an exploratory calculation after scoring, using the actual pattern of missing grades. All new grades are hypothetical. We ask whether the question rule finishes **strictly ahead** after complete grading. A tie counts as no. The decision stays open until every completion agrees. We assign one unit of work to resolving a single pair.

[Exact results](review-costs.json) · [Planner](transfer_review.py) · [First nine-pair example](review.md) · [Reader guide](reader-guide.md)

## Cost of guessing the wrong rate

Suppose the chance of an ungraded pair being a definite match is either 10% or 50%, independently for each pair. In a third scenario the common rate is drawn once, uniformly between zero and one, and shared by all 27 pairs. These are assumptions for testing the order. The original judgments give us no reliable rate for the missing ones.

| How to choose the next review | Actual rate 10% | Actual rate 50% | Unknown shared rate |
| --- | ---: | ---: | ---: |
| Uniform among pairs that can still change the margin | 20.06 | 16.37 | — |
| Optimize assuming 10% | **10.32** | 14.63 | 13.78 |
| Optimize assuming 50% | 18.71 | **13.76** | 14.74 |
| Reconsider the rate after each answer | 10.88 | 14.02 | **12.97** |

Cells give expected reviews. We evaluated the random comparison only at fixed rates. All orders stop when the sign is settled. Each optimizer can change the next paper after every grade even when its assumed rate stays fixed. The two fixed-rate optima start on opposite sides of the comparison, checking a possible loss at 10% and a possible gain at 50%. Ties use the first group in sorted order.

With **14 reviews** and a 10% rate, the order designed for 50% finishes only 12.6% of the time. Updating raises this to 84.8%. In the shared-rate scenario updating finishes within 17 reviews at least 90% of the time. The best possible worst-case guarantee is still **27**. Seven favorable reviews can establish a lead and nine can rule it out.

## What updating does

Give the two fixed rates equal prior odds. After $n$ checks with $m$ misses, their likelihood ratio in favor of 50% is $5^n/9^m$. Choose the next paper using the rule for 50% when the ratio exceeds one and the rule for 10% otherwise. A definite first result therefore switches the rule. One miss leaves it unchanged.

Is it enough to toss a coin once and choose between the two optimized orders? At 50% the penalty for using the other order is 0.870 extra reviews. At 10% the penalty is 8.393. A coin that selects the 50% order with probability $q$ has penalties $0.870(1-q)$ and $8.393q$. Equalizing them minimizes the larger penalty at **0.788**. Updating lowered it to **0.556**.

This comparison covers these two orders and these two possible rates. The update rule was devised after seeing the costs. Its performance on different searches, reviewer disagreements, variable reading times or grades clustered by topic remains unknown.

## Checking 134,217,728 possible answers

Start with the observed lead of two. Remove any side of a case with a known definite hit. Its success is already in the lead. For the two remaining lists keep counts of unknowns unique to summary, unique to question and shared. If $A,B,S$ indicate at least one hit in each respective group, the additional margin from this case is

$$ (1-S)(B-A). $$

A shared hit erases both opportunities in that case. A hit unique to summary costs one point and leaves the other side a chance to recover it. A miss removes just one option. Lists without a shared unknown split into separate terms. Cases with the same counts can exchange places without changing costs under these models.

The program computes upper and lower bounds on the lead after each answer. While the sign is uncertain it tries every distinct type of review, adds one to its expected remaining cost and keeps the cheapest. For the worst case it instead minimizes the larger cost of the two answers. Random choice gives each active pair an equal chance, including all members of repeated groups.

We count the completions at each stop by the number of remaining definite grades. Independently, we enumerate grades within each case and combine their totals across cases. Both calculations agree on the number of wins and non-wins for each possible total of definite grades, covering $2^{27}$ completions. The private replay repeats this directly on the original lists. [Tests](test_transfer_review.py) compare smaller examples against exhaustive review orders and replay every assignment from the first study.

## Replay or request one private item

From the repository root, run `python3 research/question-search/transfer_review.py --check` using only Git and the Python standard library. Run `just verify-search` to include the private rankings and grades. The public file contains anonymous counts and costs. The coordinator can ask for one item as follows.

```bash
run=.local/question-search
mkdir -p "$run/transfer/round-1"
python3 research/question-search/transfer_review.py --verify "$run" --rate update \
  --next "$run/transfer/round-1/review.json"
```

The file contains only the year, topic and paper identifiers. Use `--answers` with a private [answer file](review.md#prepare-a-private-review) to recompute bounds, and write to a fresh path for each new request. The command refuses to overwrite a file. Missing answers and disagreements stay ungraded. If testing multiple orders, first collect independent judgments of the entire set with the order and methods hidden. A single adaptive reading path cannot supply all the answers needed to compare other orders.
