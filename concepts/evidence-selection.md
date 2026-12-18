# Choosing the next source of evidence

Suppose an abstract gives a ratio, a 95% interval and a p-value that seem inconsistent. Should a reviewer open a table, check for a correction, or move to another paper?

The [PubMed screen](../research/statistical-checks/) can find a passage. Choosing what to read next requires a different input. We need to know how various answers would affect the review decision.

The [evidence frontier study](../research/evidence-frontier/) now tests two smaller decisions with real literature judgments. It prices the lookup of an existing field in a case description and prioritizes which trial questions deserve a full-text check. These outcomes describe retrieval and reading behavior. A test of whether a reviewer reaches a better decision still needs independent adjudication.

In the [60-case search](../research/question-search/), nine missing relevance judgments could change which method wins. The [review calculation](../research/question-search/review.md) shows which one to buy first, how to update a shared probability of relevance and when enough answers have arrived. Run `python3 research/question-search/review.py` to try it without the literature database.

## A proposed experiment

The following is a research design. The current planner accepts specified probabilities and utilities. It has no fitted model of reviewer behavior.

| Element | Example in a literature review |
| --- | --- |
| Decision | Resolve the flag, keep it unresolved, or send it for independent review. |
| Uncertainty | A number was transcribed incorrectly, the test used a different comparison, or the available text is insufficient. |
| Observation | Read the methods, locate the matching table row, or retrieve a correction notice. “Unavailable” is an answer. |
| Cost | Reviewer minutes, access delay, and the opportunity cost of skipping another case. |
| Hard constraint | A source is unavailable, a deadline has passed, or two reviews require different people. |
| Outcome | Agreement with independent adjudication, with review time and unresolved cases reported separately. |

A useful first dataset would record each check, what was visible before it, the result, time spent, and the final adjudication. Sample unflagged passages as well. A collection consisting only of escalations cannot estimate how often the screen misses issues.

## Three distinct roles

**Estimate possible answers.** A hierarchical Bayesian model could pool sparse observations across related reporting formats, fields, and study designs. Keep uncertainty about those rates when computing expected utility. A publisher copy and an index entry may reproduce the same mistake. Model their dependence or test how much the decision changes when dependence varies. The [overlap experiment](../research/value-of-information/overlap.py) does this for a small synthetic case.

**Decide which actions are feasible.** Begin with a simple time limit and a list of available sources. Constraint programming becomes useful when several reviews compete for staff, access windows, or prerequisites. If a follow-up takes ten minutes and only five remain, remove it from the available actions.

**Choose among feasible actions.** Use [expected net value](when-to-ask.md) to weigh stopping against acquiring more information. The exact planner provides a reference for small problems. A learned policy can be compared with that reference as the number of possible histories grows.

## How to test it

1. Fully review a modest collection of cases so that several alternative reading sequences can be replayed. Keep reports from the same study together when splitting training and evaluation data.
2. Fix a review budget and predefine the costs of a mistaken resolution, an unnecessary escalation, and an unresolved case. Show how the ranking changes under plausible alternatives.
3. Compare a fixed reading order, a one-step rule, and a policy that values follow-ups. Measure elapsed time, errors, unresolved cases, and net utility on held-out cases.
4. Check whether the policies still help when related sources repeat each other, retrieval fails, or reviewer times change.

A record of just the checks a previous reviewer chose leaves the outcomes of skipped checks unknown. Report that gap before treating a replay score as evidence that a different policy would help.
