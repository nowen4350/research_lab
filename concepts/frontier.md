# How would we know a research agent helped?

**Challenge.** Before looking up an answer, predict which missing observation will most improve a decision. Commit the prediction, pay for the observation, then let someone else check the decision on cases the agent has never seen.

The long-term ambition is to find evidence that shortens the path to a better outcome in cholangiocarcinoma. A tractable first decision is whether a reviewer should count two studies as independent. The [cohort comparison](../research/early-warning/cohorts.md) gives an example where the safest answer is to leave the exact overlap unresolved. The research problem extends to logistics and to any field where checking a claim costs something.

## One claim through the system

| Representation | What it contributes | What remains uncertain |
| --- | --- | --- |
| Search results | An article reports that 53 participants appeared in earlier work. | Which study? Which time window? |
| Source graph | The reference attached to that number points to a study restricted to one tumor site. A different reference appears in the discussion. | How many participants do the reports actually share? |
| Logical constraints | The larger cohort has only 35 people with that site. Under stable classifications the cited study cannot account for all 53. | A feasible alternative still needs evidence. |
| Probability model | Alternative amounts of overlap imply different amounts of information in a second result. A model could average over them or report sensitivity. | Which dependence assumptions are justified? |
| Decision rule | Keep estimates separate, check the original source, or report a range. | Would that choice improve a review enough to justify extra work? |

The [English claim checker](../research/agent-language/) verifies limited statements about citations. [Prolog](../research/early-warning/warning.pl) finds feasible counts. [Lean](../research/early-warning/Warning.lean) proves the arithmetic given its assumptions. The mapping from prose to those assumptions still needs a source and a reviewer. The notebook keeps [questions](../frontier/questions.md), citations and unresolved alternatives together.

## How to choose a question

Let `h` be what the investigator knows and `b` the remaining time. A decision `a` has utility `u(a, θ)` in an unknown state `θ`. A question `q` takes time `t(q)` and incurs cost `c(q)` in the same units as utility. The time budget limits feasibility. The cost represents additional burden, without counting the same time twice.

$$
S(h) = \max_a \mathbb E[u(a,\theta) \mid h]
$$

$$
V(h,b) = \max\left\{ S(h),\
 \max_{q\,\mathrm{feasible}} \left[
 -c(q) + \sum_y P(y\mid h,q)\,V(h\cup\{(q,y)\}, b-t(q))
 \right]\right\}.
$$

`S` is the value of stopping now. For each feasible question, average the best future decision over its possible answers, including unavailable or inconclusive answers, and subtract the cost of asking. If none is worthwhile, stop. A cheap search might be useful solely because one answer makes a costly second check unnecessary.

A constraint solver could enforce dependencies and assign reviewers under deadlines. A hierarchical model could estimate how informative an answer is when evidence comes from related populations. Test both against simple baselines. The [shipment example](../research/early-warning/#what-would-we-pay-to-learn-next) shows that a wrong assumption about borrowing can reverse a benefit.

This is sequential decision making under partial information. The [small experiments](../research/value-of-information/) know the possible states and solve them exactly. They also test policies learned from simulated experience. For real reviews the reward can arrive late or remain unobserved. Training an agent to maximize citations or confidence would give it a different objective.

## What did the first checks show?

The [clinical search](../research/question-search/) found more known matches when the question type was available. Missing judgments could reverse the lead. In the [replication forecast](../research/replication/), all target measurements were available for scoring. A rule that predicted a saving of 0.48 instead lost 0.15 against stopping. Forecasting **where a decision will change** and forecasting **whether changing it will help** require separate checks.

In [the flight test](../research/transit/), the model chose updates that changed 761 alert decisions. Checking the closest calls changed only 603 decisions but saved 76 more points at the same price. Compare **which errors a change prevents** and **which errors it introduces**. Repeat the comparison by site or destination before relying on the average.

## A proposed test

1. **Freeze tasks before scoring.** Separate reports from the same trial or cohort, then split by source group and time. Keep related versions on the same side of the split. Use dated text that was actually available at the cutoff.
2. **Record the prediction.** Give each policy the same starting evidence, decisions and time. Log the proposed question, predicted net gain, remaining uncertainty and a stopping rule before retrieving anything. Include stopping immediately, a fixed checklist and simple search as baselines.
3. **Pay real costs.** Count unanswered searches, context gathering, compute, time waiting and independent verification. Compare a low-cost first pass with selective escalation against a full review.
4. **Score outcomes independently.** For an evidence review, blind adjudicators to the method. Ask whether the final claim is supported and the decision justified. For a delivery alert, use an observed deadline and a prespecified cost for false alarms and missed delays. A historical arrival time cannot show what a hypothetical reroute would have achieved.
5. **Publish failures.** Compare average net value, uncertainty across independent groups, predicted versus observed gains, and the rate of confident false claims. Report where no policy can be scored. A benefit in logistics or evidence review leaves patient benefit an open question.

The [question notebook](../frontier/) implements the record of work and its prerequisites. Its initial priorities are human judgments. The experiments above describe what evidence would be needed to replace those judgments with a learned policy.
